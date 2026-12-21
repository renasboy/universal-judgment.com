from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from board.models import Report


class Command(BaseCommand):
    help = "List unresolved reports, or hide/dismiss by report ID."

    def add_arguments(self, parser):
        choice = parser.add_mutually_exclusive_group()
        for action in ("hide", "dismiss"):
            choice.add_argument("--" + action, type=int)

    @transaction.atomic
    def handle(self, hide=None, dismiss=None, **kwargs):
        reports = Report.objects.select_related("subject", "review").order_by("created")
        if hide is None and dismiss is None:
            for report in reports:
                text = (
                    report.review.body if report.review else report.subject.description
                )
                if report.review:
                    text = (
                        text,
                        list(
                            report.review.responses.exclude(body="").values_list(
                                "pk", "body"
                            )
                        ),
                    )
                self.stdout.write(f"{report.pk} {report.subject.name!r} {text!r}")
            return
        report = reports.filter(pk=hide if hide is not None else dismiss).first()
        if not report:
            raise CommandError("Unknown report")
        if hide is not None:
            target = report.review or report.subject
            target.hidden = True
            target.save(update_fields=["hidden"])
        Report.objects.filter(subject=report.subject, review=report.review).delete()
