"""
Docker service — the ONLY module in the codebase that talks to the Docker
Engine directly. All routes/services that need to create, inspect, or remove
real containers go through the functions in this file (never through
subprocess, and never from inside a route).
"""
import re
from typing import Optional, Dict, Any

import docker
from docker.errors import ImageNotFound, APIError, NotFound, DockerException
from fastapi import HTTPException, status

from utils.logger import get_logger

logger = get_logger(__name__)

# ---------------------------------------------------------------------------
# Security: only these base image names (any tag) may be deployed through
# the platform. Anything else is rejected before it ever reaches Docker.
# ---------------------------------------------------------------------------
ALLOWED_IMAGES = {
    "nginx", "httpd", "python", "node", "redis", "mysql", "postgres", "ubuntu", "prekshitha-demo",
}

CONTAINER_NAME_PREFIX = "cloudops-dep-"

# Docker statuses a container.status can be, per the Docker Engine API.
KNOWN_DOCKER_STATUSES = {"running", "paused", "exited", "restarting", "dead", "created"}


def _get_client() -> "docker.DockerClient":
    """
    Creates a Docker client for this call and verifies the daemon is
    reachable. Raises a clean HTTPException instead of letting a raw
    DockerException reach the caller.
    """
    try:
        client = docker.from_env()
        client.ping()
        return client
    except DockerException as exc:
        logger.error(f"Docker daemon unavailable: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Docker daemon is unavailable. Make sure Docker Desktop is running "
                   "and that /var/run/docker.sock is mounted into the backend container.",
        )


def validate_image(image: str) -> None:
    """Rejects any image whose base name isn't on the platform whitelist."""
    if not image:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Docker image is required.")
    base = image.split(":")[0].split("/")[-1].lower()
    if base not in ALLOWED_IMAGES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image '{image}' is not permitted. Allowed images: "
                   f"{', '.join(sorted(ALLOWED_IMAGES))}",
        )


def _safe_container_name(deployment_name: str, deployment_id: str) -> str:
    slug = re.sub(r"[^a-zA-Z0-9_.-]", "-", deployment_name.lower()).strip("-") or "deployment"
    return f"{CONTAINER_NAME_PREFIX}{slug}-{deployment_id[:8]}"


def create_container(
    deployment_name: str,
    deployment_id: str,
    image: str,
    host_port: int,
    container_port: int,
) -> Dict[str, Any]:
    """Pulls (if needed) and runs a real Docker container for a new deployment."""
    validate_image(image)
    client = _get_client()
    name = _safe_container_name(deployment_name, deployment_id)

    try:
        container = client.containers.run(
            image=image,
            name=name,
            detach=True,
            ports={f"{container_port}/tcp": host_port},
            labels={"cloudops.deployment_id": deployment_id, "cloudops.managed": "true"},
        )
    except ImageNotFound:
        logger.error(f"Image not found while creating container for '{deployment_name}': {image}")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Docker image '{image}' was not found.")
    except APIError as exc:
        message = str(exc)
        if "port is already allocated" in message.lower():
            logger.error(f"Port conflict creating container for '{deployment_name}': {message}")
            raise HTTPException(status.HTTP_409_CONFLICT, f"Host port {host_port} is already in use.")
        if "Conflict" in message and "already in use" in message.lower():
            logger.error(f"Name conflict creating container for '{deployment_name}': {message}")
            raise HTTPException(status.HTTP_409_CONFLICT, f"A container named '{name}' already exists.")
        logger.error(f"Docker API error creating container for '{deployment_name}': {message}")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Docker error: {message}")

    container.reload()
    logger.info(f"Container '{name}' ({container.short_id}) created for deployment '{deployment_name}' "
                f"[image={image}, {host_port}->{container_port}].")

    return {
        "container_id": container.id,
        "container_name": name,
        "status": container.status,
    }


def inspect_container(container_id: str) -> Optional[Dict[str, Any]]:
    """
    Returns live container facts (status/image/ports), or None if the
    container no longer exists (e.g. removed outside the platform).
    """
    if not container_id:
        return None
    client = _get_client()
    try:
        container = client.containers.get(container_id)
    except NotFound:
        return None
    container.reload()

    ports = container.attrs.get("NetworkSettings", {}).get("Ports", {}) or {}
    host_port, container_port = None, None
    for cport, bindings in ports.items():
        if bindings:
            container_port = int(cport.split("/")[0])
            host_port = int(bindings[0]["HostPort"])
            break

    image_tags = container.image.tags
    return {
        "status": container.status,  # running / exited / paused / restarting / dead / created
        "image": image_tags[0] if image_tags else container.attrs["Config"]["Image"],
        "host_port": host_port,
        "container_port": container_port,
    }


def remove_container(container_id: str) -> None:
    """Stops and force-removes a container. No-op if it's already gone."""
    if not container_id:
        return
    client = _get_client()
    try:
        container = client.containers.get(container_id)
    except NotFound:
        logger.warning(f"Container {container_id} already absent; nothing to remove.")
        return

    try:
        container.stop(timeout=5)
    except APIError as exc:
        logger.warning(f"Error stopping container {container_id} before removal: {exc}")

    try:
        container.remove(force=True)
        logger.info(f"Container {container_id} removed.")
    except APIError as exc:
        logger.error(f"Error removing container {container_id}: {exc}")
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Failed to remove container: {exc}")


def recreate_container(
    deployment_name: str,
    deployment_id: str,
    old_container_id: Optional[str],
    image: str,
    host_port: int,
    container_port: int,
) -> Dict[str, Any]:
    """Used on Edit Deployment when the image/ports changed: swap the container."""
    if old_container_id:
        remove_container(old_container_id)
    return create_container(deployment_name, deployment_id, image, host_port, container_port)
