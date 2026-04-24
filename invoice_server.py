from fastmcp import FastMCP
from temporal_client import get_temporal_client
from workflow import InvoiceWorkflow

mcp = FastMCP("invoice-processor")


@mcp.tool()
async def process_invoice(invoice_data: dict) -> str:
    """Start processing an invoice with the given data.

    Args:
        invoice_data: Dictionary containing:
            - id: Unique invoice identifier
            - lines: List of line items with item, amount, description

    Returns:
        Workflow ID for tracking
    """
    client = await get_temporal_client()

    # Step 1: Extract the invoice ID
    invoice_id = invoice_data.get("id", "unknown")

    # Step 2: Start the workflow execution
    await client.start_workflow(
        InvoiceWorkflow.run,
        invoice_data,
        id=f"invoice-{invoice_id}",
        task_queue="invoice-task-queue",
    )

    # Step 3: Return the workflow ID for tracking
    return f"Started processing invoice {invoice_id}. Workflow ID: invoice-{invoice_id}"

@mcp.tool()
async def approve_invoice(invoice_id: str) -> str:
    """Approve a pending invoice.

    Args:
        invoice_id: The invoice identifier
    """
    client = await get_temporal_client()

    handle = client.get_workflow_handle(f"invoice-{invoice_id}")

    await handle.signal(InvoiceWorkflow.approve_invoice)

    # Confirm the signal was sent
    return f"Sent approval signal for invoice {invoice_id}"

@mcp.tool()
async def reject_invoice(invoice_id: str) -> str:
    """Reject a pending invoice.

    Args:
        invoice_id: The invoice identifier
    """
    client = await get_temporal_client()

    handle = client.get_workflow_handle(f"invoice-{invoice_id}")

    await handle.signal(InvoiceWorkflow.reject_invoice)

    # Confirm the signal was sent
    return f"Sent rejection signal for invoice {invoice_id}"

@mcp.tool()
async def get_invoice_status(invoice_id: str) -> str:
    """Get the current status of an invoice.

    Args:
        invoice_id: The invoice identifier
    """
    client = await get_temporal_client()

    handle = client.get_workflow_handle(f"invoice-{invoice_id}")

    status = await handle.query(InvoiceWorkflow.get_status)

    # Return the status to the user
    return f"Invoice {invoice_id} status: {status}"

if __name__ == "__main__":
    # Initialize and run the server using stdio transport
    mcp.run(transport='stdio')