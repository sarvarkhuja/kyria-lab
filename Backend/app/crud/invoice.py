from typing import Optional, List
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.invoice import Invoice, InvoiceStatus
from app.schemas.invoice import InvoiceCreate, InvoiceUpdate


class CRUDInvoice:
    """CRUD operations for Invoice model"""

    async def create(self, db: AsyncSession, *, obj_in: InvoiceCreate) -> Invoice:
        """
        Create a new invoice

        Args:
            db: Database session
            obj_in: Invoice creation schema

        Returns:
            Created invoice instance
        """
        db_obj = Invoice(
            invoice_number=obj_in.invoice_number,
            client_name=obj_in.client_name,
            issue_date=obj_in.issue_date,
            due_date=obj_in.due_date,
            amount=obj_in.amount,
            status=obj_in.status,
            notes=obj_in.notes,
        )
        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def get(self, db: AsyncSession, *, id: int) -> Optional[Invoice]:
        """
        Get invoice by ID

        Args:
            db: Database session
            id: Invoice ID

        Returns:
            Invoice instance or None if not found
        """
        result = await db.execute(select(Invoice).where(Invoice.id == id))
        return result.scalar_one_or_none()

    async def get_by_invoice_number(
        self, db: AsyncSession, *, invoice_number: str
    ) -> Optional[Invoice]:
        """
        Get invoice by invoice number

        Args:
            db: Database session
            invoice_number: Unique invoice number

        Returns:
            Invoice instance or None if not found
        """
        result = await db.execute(
            select(Invoice).where(Invoice.invoice_number == invoice_number)
        )
        return result.scalar_one_or_none()

    async def get_multi(
        self,
        db: AsyncSession,
        *,
        skip: int = 0,
        limit: int = 100,
        status: Optional[InvoiceStatus] = None,
        client_name: Optional[str] = None,
    ) -> List[Invoice]:
        """
        Get multiple invoices with optional filtering

        Args:
            db: Database session
            skip: Number of records to skip (pagination)
            limit: Maximum number of records to return
            status: Optional status filter
            client_name: Optional client name filter (partial match)

        Returns:
            List of invoice instances
        """
        query = select(Invoice)

        # Apply filters
        if status is not None:
            query = query.where(Invoice.status == status)
        if client_name is not None:
            query = query.where(Invoice.client_name.ilike(f"%{client_name}%"))

        # Apply pagination and ordering
        query = query.order_by(Invoice.created_at.desc()).offset(skip).limit(limit)

        result = await db.execute(query)
        return list(result.scalars().all())

    async def count(
        self,
        db: AsyncSession,
        *,
        status: Optional[InvoiceStatus] = None,
        client_name: Optional[str] = None,
    ) -> int:
        """
        Count invoices with optional filtering

        Args:
            db: Database session
            status: Optional status filter
            client_name: Optional client name filter

        Returns:
            Total count of invoices
        """
        query = select(func.count(Invoice.id))

        # Apply filters
        if status is not None:
            query = query.where(Invoice.status == status)
        if client_name is not None:
            query = query.where(Invoice.client_name.ilike(f"%{client_name}%"))

        result = await db.execute(query)
        return result.scalar_one()

    async def update(
        self, db: AsyncSession, *, db_obj: Invoice, obj_in: InvoiceUpdate
    ) -> Invoice:
        """
        Update an invoice

        Args:
            db: Database session
            db_obj: Existing invoice instance
            obj_in: Invoice update schema

        Returns:
            Updated invoice instance
        """
        update_data = obj_in.model_dump(exclude_unset=True)

        for field, value in update_data.items():
            setattr(db_obj, field, value)

        db.add(db_obj)
        await db.commit()
        await db.refresh(db_obj)
        return db_obj

    async def delete(self, db: AsyncSession, *, id: int) -> Optional[Invoice]:
        """
        Delete an invoice

        Args:
            db: Database session
            id: Invoice ID

        Returns:
            Deleted invoice instance or None if not found
        """
        invoice = await self.get(db, id=id)
        if invoice:
            await db.delete(invoice)
            await db.commit()
        return invoice


# Create a singleton instance
invoice = CRUDInvoice()
