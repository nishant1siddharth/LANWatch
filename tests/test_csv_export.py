"""
tests/test_csv_export.py – CSV export produces valid output.
"""
import io
import csv
import pytest


class TestCsvExport:
    def test_csv_devices_accessible(self, client, registered_user, app):
        """CSV device export returns 200 with correct content-type."""
        response = client.get("/reports/csv/devices")
        assert response.status_code == 200
        assert "text/csv" in response.content_type

    def test_csv_devices_has_header(self, client, registered_user, app):
        """The first row of the CSV is the expected header."""
        response = client.get("/reports/csv/devices")
        content = response.data.decode("utf-8")
        reader = csv.reader(io.StringIO(content))
        header = next(reader)
        assert "MAC" in header
        assert "IP" in header
        assert "Trust Status" in header

    def test_csv_scans_accessible(self, client, registered_user, app):
        """CSV scan export returns 200."""
        response = client.get("/reports/csv/scans")
        assert response.status_code == 200
        assert "text/csv" in response.content_type

    def test_csv_scans_has_header(self, client, registered_user, app):
        response = client.get("/reports/csv/scans")
        content = response.data.decode("utf-8")
        reader = csv.reader(io.StringIO(content))
        header = next(reader)
        assert "Subnet" in header
        assert "Status" in header

    def test_pdf_report_accessible(self, client, registered_user, app):
        """PDF report returns 200 with application/pdf content type."""
        response = client.get("/reports/pdf")
        assert response.status_code == 200
        assert "application/pdf" in response.content_type
