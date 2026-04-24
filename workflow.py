from temporalio import workflow
from datetime import timedelta

#A Workflow Definition is essentially a function that can store state and orchestrates the execution of Activities.
with workflow.unsafe.imports_passed_through():
    from activities import process_payment

@workflow.defn
class InvoiceWorkflow:
    def __init__(self) -> None:
        self.approved: bool | None = None
        self.status: str = "Processing"

    # signals are async functions that can be called by the client to update the workflow state
    @workflow.signal
    async def approve_invoice(self) -> None:
        """Signal to approve the invoice."""
        workflow.logger.info("Invoice approved via signal")
        self.approved = True

    @workflow.signal
    async def reject_invoice(self) -> None:
        """Signal to reject the invoice."""
        workflow.logger.info("Invoice rejected via signal")
        self.approved = False

    # queries are synchronous and read-only functions that can be called by the client to get the current workflow state
    @workflow.query
    def get_status(self) -> str:
        """Query to get current invoice status."""
        return self.status
    
    @workflow.run
    async def run(self, invoice: dict) -> str:
        """Process an invoice with human approval.

        Args:
            invoice: Dictionary containing invoice lines and metadata
        """
        self.status = "Awaiting approval"

        await workflow.wait_condition(
            lambda: self.approved is not None,
            timeout=timedelta(minutes=5),
        )
        if self.approved is None:
            self.approved = False
            self.status = "Approval timeout - invoice rejected"
            return "REJECTED"

        if not self.approved:
            self.status = "Rejected by approver"
            return "REJECTED"

        self.status = "Processing payments"

        for line in invoice.get("lines", []):
            await workflow.sleep(timedelta(seconds=5))

            await workflow.execute_activity(
                process_payment,
                line,
                start_to_close_timeout=timedelta(seconds=30),
            )

        self.status = "Completed"
        return "COMPLETED"
