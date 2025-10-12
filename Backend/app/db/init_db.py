from sqlalchemy.ext.asyncio import AsyncSession
from app.db.base import Base
from app.db.session import engine
from app.utils.logger import logger


async def init_db():
    """
    Initialize database by creating all tables
    """
    try:
        async with engine.begin() as conn:
            # Create all tables
            await conn.run_sync(Base.metadata.create_all)
            logger.info("Database tables created successfully")
    except Exception as e:
        logger.error(f"Error creating database tables: {e}")
        raise


async def drop_db():
    """
    Drop all database tables (use with caution!)
    """
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            logger.info("Database tables dropped successfully")
    except Exception as e:
        logger.error(f"Error dropping database tables: {e}")
        raise


if __name__ == "__main__":
    import asyncio

    async def main():
        logger.info("Initializing database...")
        await init_db()
        logger.info("Database initialization complete!")

    asyncio.run(main())
