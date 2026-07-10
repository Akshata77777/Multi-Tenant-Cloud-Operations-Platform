"""
Seed script — creates the first System Administrator account and a demo
tenant/deployment so the platform is usable immediately after setup.

Run with:  python seed.py
"""
from database.session import SessionLocal, init_db
from models.user import User, UserRole
from models.tenant import Tenant
from models.deployment import Deployment
from models.policy import Policy, PolicyType
from auth.password_handler import hash_password


def seed():
    init_db()
    db = SessionLocal()
    try:
        existing_admin = db.query(User).filter(User.role == UserRole.SYSTEM_ADMIN).first()
        if existing_admin:
            print(f"System admin already exists: {existing_admin.email}")
            return

        admin = User(
            full_name="System Administrator",
            email="admin@example.com",
            hashed_password=hash_password("Admin@123"),
            role=UserRole.SYSTEM_ADMIN,
        )
        db.add(admin)

        tenant = Tenant(
            name="Acme Corp",
            description="Demo tenant for evaluation purposes",
            contact_email="ops@example.com",
        )
        db.add(tenant)
        db.commit()
        db.refresh(tenant)

        deployment = Deployment(
            tenant_id=tenant.id,
            name="acme-web-frontend",
            environment="production",
            version="1.2.0",
            desired_config={"replicas": 3, "cpu_limit": "500m"},
            current_config={"replicas": 3, "cpu_limit": "500m"},
        )
        db.add(deployment)

        policy = Policy(tenant_id=tenant.id, policy_type=PolicyType.ALERT_ONLY,
                         description="Default alert-only policy")
        db.add(policy)

        db.commit()
        print("Seed data created successfully.")
        print("Login with: admin@cloudops.local / Admin@123")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
