#!/usr/bin/env python3
"""
Database initialization script
Creates database tables and initial superuser
"""
import asyncio
import sys
import os
from pathlib import Path

# Add the parent directory to the Python path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import engine, AsyncSessionLocal
from app.db.base import Base
from app.models import User
from app.core.security import get_password_hash
from app.utils.logger import logger


async def create_tables():
    """Create all database tables"""
    try:
        async with engine.begin() as conn:
            # Drop all tables (use with caution!)
            # await conn.run_sync(Base.metadata.drop_all)

            # Create all tables
            await conn.run_sync(Base.metadata.create_all)

        logger.info("Database tables created successfully")
        return True
    except Exception as e:
        logger.error(f"Error creating tables: {e}")
        return False


async def create_superuser(
    username: str = "admin",
    email: str = "admin@example.com",
    password: str = "admin123",
    full_name: str = "System Administrator"
) -> bool:
    """Create initial superuser"""
    async with AsyncSessionLocal() as session:
        try:
            # Check if superuser already exists
            result = await session.execute(
                select(User).where(User.email == email)
            )
            existing_user = result.scalar_one_or_none()

            if existing_user:
                logger.warning(f"User with email {email} already exists")
                return False

            # Create superuser
            superuser = User(
                username=username,
                email=email,
                full_name=full_name,
                hashed_password=get_password_hash(password),
                is_active=True,
                is_superuser=True
            )

            session.add(superuser)
            await session.commit()
            await session.refresh(superuser)

            logger.info(f"Superuser created successfully: {username} ({email})")
            logger.info(f"Superuser ID: {superuser.id}")
            return True

        except Exception as e:
            await session.rollback()
            logger.error(f"Error creating superuser: {e}")
            return False


async def init_database():
    """Initialize database with tables and superuser"""
    logger.info("Starting database initialization...")

    # Create tables
    tables_created = await create_tables()
    if not tables_created:
        logger.error("Failed to create tables")
        return False

    # Get superuser credentials from environment or use defaults
    admin_username = os.getenv("ADMIN_USERNAME", "admin")
    admin_email = os.getenv("ADMIN_EMAIL", "admin@example.com")
    admin_password = os.getenv("ADMIN_PASSWORD", "admin123")
    admin_full_name = os.getenv("ADMIN_FULL_NAME", "System Administrator")

    # Create superuser
    superuser_created = await create_superuser(
        username=admin_username,
        email=admin_email,
        password=admin_password,
        full_name=admin_full_name
    )

    if superuser_created:
        logger.info("Database initialization completed successfully!")
        logger.info(f"Superuser credentials:")
        logger.info(f"  Username: {admin_username}")
        logger.info(f"  Email: {admin_email}")
        logger.info(f"  Password: {admin_password}")
        logger.info("Please change the password after first login!")
    else:
        logger.warning("Superuser may already exist or creation failed")

    return True


async def reset_database():
    """Reset database (drop and recreate all tables)"""
    logger.warning("Resetting database - ALL DATA WILL BE LOST!")

    try:
        async with engine.begin() as conn:
            # Drop all tables
            await conn.run_sync(Base.metadata.drop_all)
            logger.info("All tables dropped")

            # Recreate all tables
            await conn.run_sync(Base.metadata.create_all)
            logger.info("All tables recreated")

        return True
    except Exception as e:
        logger.error(f"Error resetting database: {e}")
        return False


def main():
    """Main function"""
    import argparse

    parser = argparse.ArgumentParser(description="Database initialization script")
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset database (drop all tables and recreate)"
    )
    parser.add_argument(
        "--username",
        type=str,
        default="admin",
        help="Superuser username (default: admin)"
    )
    parser.add_argument(
        "--email",
        type=str,
        default="admin@example.com",
        help="Superuser email (default: admin@example.com)"
    )
    parser.add_argument(
        "--password",
        type=str,
        default="admin123",
        help="Superuser password (default: admin123)"
    )
    parser.add_argument(
        "--full-name",
        type=str,
        default="System Administrator",
        help="Superuser full name (default: System Administrator)"
    )

    args = parser.parse_args()

    async def run():
        if args.reset:
            logger.warning("RESET MODE: This will delete all data!")
            response = input("Are you sure you want to continue? (yes/no): ")
            if response.lower() != "yes":
                logger.info("Reset cancelled")
                return

            if await reset_database():
                logger.info("Database reset completed")
            else:
                logger.error("Database reset failed")
                sys.exit(1)

        # Initialize database
        await init_database()

        # Create superuser with custom credentials if provided
        if args.username != "admin" or args.email != "admin@example.com":
            await create_superuser(
                username=args.username,
                email=args.email,
                password=args.password,
                full_name=args.full_name
            )

    # Run the async function
    asyncio.run(run())


if __name__ == "__main__":
    main()
