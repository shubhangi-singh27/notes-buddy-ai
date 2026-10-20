from django.core.management.base import BaseCommand
from documents.models import Document
from documents.tasks import process_document

class Command(BaseCommand):
    help = "Re-chunk and re-embed all documents"

    def handle(self, *args, **kwargs):
        docs = Document.objects.filter(status="ready")
        for doc in docs:
            process_document.delay(doc.id)

        self.stdout.write(self.style.SUCCESS(f"Re-processing trigerred"))