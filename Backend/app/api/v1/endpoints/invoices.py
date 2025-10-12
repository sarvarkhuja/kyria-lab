from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional

from app.db.session import get_db
from app.crud import invoice as crud_invoice
from app.schemas.invoice import (
    InvoiceCreate,
    InvoiceUpdate,
    InvoiceResponse,
    InvoiceListResponse
)
from app.models.invoice import InvoiceStatus
from app.utils.logger import logger

router = APIRouter(prefix="/invoices", tags=["invoices"])


@router.post("", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def create_invoice(
    invoice_data: InvoiceCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new invoice

    - **invoice_number**: Unique invoice identifier
    - **client_name**: Name of the client
    - **issue_date**: Date when invoice was issued
    - **due_date**: Payment due date
    - **amount**: Invoice amount (must be positive)
    - **status**: Invoice status (draft, sent, paid, cancelled)
    - **notes**: Optional notes
    """
    try:
        # Check if invoice number already exists
        existing_invoice = await crud_invoice.get_by_invoice_number(
            db, invoice_number=invoice_data.invoice_number
        )
        if existing_invoice:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invoice with number '{invoice_data.invoice_number}' already exists"
            )

        invoice = await crud_invoice.create(db, obj_in=invoice_data)
        logger.info(f"Created invoice {invoice.id} with number {invoice.invoice_number}")
        return invoice

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error creating invoice: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create invoice"
        )


@router.get("", response_model=InvoiceListResponse)
async def list_invoices(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=100, description="Maximum number of records to return"),
    status_filter: Optional[InvoiceStatus] = Query(None, alias="status", description="Filter by status"),
    client_name: Optional[str] = Query(None, description="Filter by client name (partial match)"),
    db: AsyncSession = Depends(get_db)
):
    """
    List all invoices with optional filtering and pagination

    - **skip**: Number of records to skip (for pagination)
    - **limit**: Maximum number of records to return (1-100)
    - **status**: Filter by invoice status
    - **client_name**: Filter by client name (case-insensitive partial match)
    """
    try:
        invoices = await crud_invoice.get_multi(
            db,
            skip=skip,
            limit=limit,
            status=status_filter,
            client_name=client_name
        )

        total = await crud_invoice.count(
            db,
            status=status_filter,
            client_name=client_name
        )

        return InvoiceListResponse(total=total, invoices=invoices)

    except Exception as e:
        logger.error(f"Error listing invoices: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve invoices"
        )


@router.get("/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Get a specific invoice by ID

    - **invoice_id**: The unique identifier of the invoice
    """
    try:
        invoice = await crud_invoice.get(db, id=invoice_id)

        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice with id {invoice_id} not found"
            )

        return invoice

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting invoice {invoice_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve invoice"
        )


@router.put("/{invoice_id}", response_model=InvoiceResponse)
async def update_invoice(
    invoice_id: int,
    invoice_data: InvoiceUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Update an existing invoice

    - **invoice_id**: The unique identifier of the invoice
    - All fields are optional, only provided fields will be updated
    """
    try:
        # Get existing invoice
        invoice = await crud_invoice.get(db, id=invoice_id)

        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice with id {invoice_id} not found"
            )

        # Check if invoice_number is being updated and if it conflicts
        if invoice_data.invoice_number and invoice_data.invoice_number != invoice.invoice_number:
            existing_invoice = await crud_invoice.get_by_invoice_number(
                db, invoice_number=invoice_data.invoice_number
            )
            if existing_invoice:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invoice with number '{invoice_data.invoice_number}' already exists"
                )

        # Update invoice
        updated_invoice = await crud_invoice.update(db, db_obj=invoice, obj_in=invoice_data)
        logger.info(f"Updated invoice {invoice_id}")
        return updated_invoice

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error updating invoice {invoice_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update invoice"
        )


@router.delete("/{invoice_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Delete an invoice

    - **invoice_id**: The unique identifier of the invoice
    """
    try:
        invoice = await crud_invoice.delete(db, id=invoice_id)

        if not invoice:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Invoice with id {invoice_id} not found"
            )

        logger.info(f"Deleted invoice {invoice_id}")
        return None

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        logger.error(f"Error deleting invoice {invoice_id}: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete invoice"
        )
