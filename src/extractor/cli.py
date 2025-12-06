"""
Invoice QC Command-line interface.

Supports extraction, validation, and full end-to-end processing.

Usage:
    # Extract only - extract PDFs to JSON
    python -m src.extractor.cli extract --pdf-dir pdfs --output extracted_invoices.json

    # Validate only - validate extracted JSON
    python -m src.extractor.cli validate --input extracted_invoices.json --report validation_report.json

    # Full run - extract + validate (end-to-end)
    python -m src.extractor.cli full-run --pdf-dir pdfs --report validation_report.json
"""

import argparse
import json
import logging
import sys
from pathlib import Path

from rich.console import Console
from rich.table import Table

from src.extractor.batch_processor import BatchProcessor
from src.extractor.invoice_extractor import InvoiceExtractor
from src.validators.qc_validator import InvoiceQCValidator

console = Console()


def setup_logging(verbose: bool = False) -> None:
    """Configure logging based on verbosity"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler()],
    )


def cmd_extract(args: argparse.Namespace) -> int:
    """Extract invoice data from PDFs."""
    setup_logging(args.verbose)

    pdf_dir = Path(args.pdf_dir)
    output = Path(args.output)

    if not pdf_dir.exists():
        console.print(f"[red]Error:[/red] Directory not found: {pdf_dir}")
        return 1

    if not pdf_dir.is_dir():
        console.print(f"[red]Error:[/red] Not a directory: {pdf_dir}")
        return 1

    console.print(f"[blue]Extracting invoices from:[/blue] {pdf_dir}")

    processor = BatchProcessor()
    result = processor.process_folder(pdf_dir, recursive=args.recursive)

    # Save results
    processor.save_results(result, output)

    # Print summary
    table = Table(title="Extraction Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Total Files", str(result.total_files))
    table.add_row("Successful", str(result.successful))
    table.add_row("Failed", str(result.failed))
    table.add_row(
        "Success Rate",
        f"{result.successful / result.total_files * 100:.1f}%" if result.total_files > 0 else "N/A",
    )
    table.add_row("Output File", str(output))

    console.print(table)

    # Show extraction errors from both failed files and files with extraction errors
    all_errors: dict[str, list[str]] = {}
    
    # Add errors from failed extractions
    all_errors.update(result.errors)
    
    # Also check for extraction errors in results (files that created invoice but have errors)
    for res in result.results:
        if not res.get("_is_valid", True) and res.get("_errors"):
            source_file = res.get("_source_file", "unknown")
            all_errors[source_file] = res.get("_errors", [])
    
    if all_errors:
        console.print("\n[yellow]Files with extraction errors:[/yellow]")
        for file_path, errors in all_errors.items():
            console.print(f"  [red]{Path(file_path).name}[/red]")
            for error in errors[:5]:  # Show up to 5 errors
                console.print(f"    • {error}")
            if len(errors) > 5:
                console.print(f"    ... and {len(errors) - 5} more error(s)")

    console.print(f"\n[green]✓[/green] Extraction complete: {output}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    """Validate extracted invoice JSON."""
    setup_logging(args.verbose)

    input_file = Path(args.input)
    report = Path(args.report)

    if not input_file.exists():
        console.print(f"[red]Error:[/red] Input file not found: {input_file}")
        return 1

    console.print(f"[blue]Validating invoices from:[/blue] {input_file}")

    # Load extracted invoices
    try:
        with open(input_file, encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        console.print(f"[red]Error:[/red] Invalid JSON: {e}")
        return 1

    # Handle both formats: {"invoices": [...]} or [...]
    if isinstance(data, dict) and "invoices" in data:
        invoice_dicts = data["invoices"]
    elif isinstance(data, list):
        invoice_dicts = data
    else:
        console.print('[red]Error:[/red] Invalid format. Expected list or {"invoices": [...]}')
        return 1

    # Run validation
    qc_validator = InvoiceQCValidator()
    qc_result = qc_validator.validate_from_dicts(invoice_dicts)

    # Build report
    report_data = qc_result.to_dict(include_details=args.verbose)

    # Save report
    with open(report, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)

    # Print summary
    summary = qc_result.summary
    table = Table(title="Validation Summary")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Total Invoices", str(summary.total_invoices))
    table.add_row("Valid", f"[green]{summary.valid_invoices}[/green]")
    table.add_row(
        "Invalid",
        f"[red]{summary.invalid_invoices}[/red]" if summary.invalid_invoices > 0 else "0",
    )
    table.add_row("Validity Rate", summary.to_dict()["validity_rate"])
    table.add_row("Report File", str(report))

    console.print(table)

    # Print top errors
    if summary.error_counts:
        console.print("\n[yellow]Top Errors:[/yellow]")
        sorted_errors = sorted(summary.error_counts.items(), key=lambda x: x[1], reverse=True)
        for error, count in sorted_errors[:5]:
            console.print(f"  [red]•[/red] {error}: {count}")

    console.print(f"\n[green]✓[/green] Validation complete: {report}")
    return 0


def cmd_full_run(args: argparse.Namespace) -> int:
    """Extract and validate invoices (end-to-end)."""
    setup_logging(args.verbose)

    pdf_dir = Path(args.pdf_dir)
    report = Path(args.report)
    extracted_output = Path(args.extracted_output) if args.extracted_output else None

    if not pdf_dir.exists():
        console.print(f"[red]Error:[/red] Directory not found: {pdf_dir}")
        return 1

    if not pdf_dir.is_dir():
        console.print(f"[red]Error:[/red] Not a directory: {pdf_dir}")
        return 1

    # Step 1: Extract
    console.print(f"\n[bold blue]Step 1: Extracting invoices from {pdf_dir}[/bold blue]")

    processor = BatchProcessor()
    extractor = InvoiceExtractor()
    batch_result = processor.process_folder(pdf_dir, recursive=args.recursive)

    console.print(f"  Extracted {batch_result.successful}/{batch_result.total_files} invoices")

    # Optionally save extracted data
    if extracted_output:
        processor.save_results(batch_result, extracted_output)
        console.print(f"  Saved extracted data to: {extracted_output}")

    # Step 2: Collect Invoice objects for validation
    console.print("\n[bold blue]Step 2: Validating invoices[/bold blue]")

    # Use already extracted invoices from batch_result, but also collect extraction errors
    invoices = []
    extraction_errors: dict[str, list[str]] = {}
    
    # Collect invoices and extraction errors from batch results
    for res in batch_result.results:
        if res.get("_is_valid") and res.get("invoice_number"):
            # Re-extract to get Invoice object for validation
            source_file = res.get("_source_file")
            if source_file:
                try:
                    result = extractor.extract(Path(source_file))
                    if result.invoice and result.is_valid:
                        invoices.append(result.invoice)
                    elif result.invoice and not result.is_valid:
                        # Invoice created but has extraction errors
                        extraction_errors[source_file] = result.errors or []
                except Exception as e:
                    extraction_errors[source_file] = [str(e)]
        elif res.get("_errors"):
            # Failed extraction
            source_file = res.get("_source_file", "unknown")
            extraction_errors[source_file] = res.get("_errors", [])

    # Run validation
    qc_validator = InvoiceQCValidator()
    qc_result = qc_validator.validate_batch(invoices)

    console.print(f"  Validated {qc_result.summary.total_invoices} invoices")

    # Build comprehensive report
    report_data = {
        "extraction": {
            "total_files": batch_result.total_files,
            "successful": batch_result.successful,
            "failed": batch_result.failed,
            "errors": extraction_errors if extraction_errors else None,
        },
        "validation": qc_result.to_dict(include_details=args.verbose),
        "invoices": batch_result.results,
    }

    # Save report
    with open(report, "w", encoding="utf-8") as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False, default=str)

    # Print final summary
    console.print("\n")
    summary = qc_result.summary

    table = Table(title="Full Run Summary")
    table.add_column("Phase", style="cyan")
    table.add_column("Metric", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("Extraction", "Total PDFs", str(batch_result.total_files))
    table.add_row("", "Successful", str(batch_result.successful))
    table.add_row("", "Failed", str(batch_result.failed))
    table.add_row("Validation", "Total Invoices", str(summary.total_invoices))
    table.add_row("", "Valid", f"[green]{summary.valid_invoices}[/green]")
    table.add_row(
        "",
        "Invalid",
        f"[red]{summary.invalid_invoices}[/red]" if summary.invalid_invoices > 0 else "0",
    )
    table.add_row("", "Validity Rate", summary.to_dict()["validity_rate"])
    table.add_row("Output", "Report", str(report))

    console.print(table)

    # Print extraction errors
    if extraction_errors:
        console.print("\n[yellow]Extraction Errors:[/yellow]")
        for file_path, errors in list(extraction_errors.items())[:5]:
            console.print(f"  [red]{Path(file_path).name}[/red]")
            for error in errors[:2]:
                console.print(f"    • {error}")
    
    # Print top validation errors
    if summary.error_counts:
        console.print("\n[yellow]Top Validation Errors:[/yellow]")
        sorted_errors = sorted(summary.error_counts.items(), key=lambda x: x[1], reverse=True)
        for error, count in sorted_errors[:5]:
            console.print(f"  [red]•[/red] {error}: {count}")

    console.print(f"\n[green]✓[/green] Full run complete: {report}")
    return 0


def cmd_info(args: argparse.Namespace) -> int:
    """Show information about a PDF."""
    setup_logging(args.verbose)

    pdf_path = Path(args.pdf_path)

    if not pdf_path.exists():
        console.print(f"[red]Error:[/red] File not found: {pdf_path}")
        return 1

    from src.extractor.text_extractor import PDFTextExtractor

    text_extractor = PDFTextExtractor()
    doc = text_extractor.extract(pdf_path)

    table = Table(title=f"PDF Info: {pdf_path.name}")
    table.add_column("Property", style="cyan")
    table.add_column("Value", style="green")

    table.add_row("File Path", str(pdf_path))
    table.add_row("Pages", str(doc.page_count))
    table.add_row("Text Length", f"{len(doc.full_text):,} characters")
    table.add_row("Tables Found", str(len(doc.all_tables)))

    if doc.metadata:
        for key, value in doc.metadata.items():
            if value:
                table.add_row(f"Meta: {key}", str(value)[:50])

    console.print(table)

    if args.verbose:
        console.print("\n[blue]First 500 characters of text:[/blue]")
        console.print(doc.full_text[:500])

    return 0


def main() -> int:
    """Entry point for the CLI"""
    parser = argparse.ArgumentParser(
        description="Invoice Extraction & Quality Control CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Extract invoices from PDFs
  python -m src.extractor.cli extract --pdf-dir ./pdfs --output extracted.json

  # Validate extracted invoices
  python -m src.extractor.cli validate --input extracted.json --report report.json

  # Full run: extract + validate
  python -m src.extractor.cli full-run --pdf-dir ./pdfs --report report.json
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Extract command
    extract_parser = subparsers.add_parser("extract", help="Extract invoice data from PDFs")
    extract_parser.add_argument(
        "--pdf-dir", "-d", required=True, help="Directory containing PDF invoices"
    )
    extract_parser.add_argument(
        "--output", "-o", default="extracted_invoices.json", help="Output JSON file path"
    )
    extract_parser.add_argument("--recursive", "-r", action="store_true", help="Process subfolders")
    extract_parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose output"
    )

    # Validate command
    validate_parser = subparsers.add_parser("validate", help="Validate extracted invoice JSON")
    validate_parser.add_argument(
        "--input", "-i", required=True, help="Input JSON file with extracted invoices"
    )
    validate_parser.add_argument(
        "--report", "-r", default="validation_report.json", help="Output validation report JSON"
    )
    validate_parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose output"
    )

    # Full-run command
    fullrun_parser = subparsers.add_parser(
        "full-run", help="Extract and validate invoices (end-to-end)"
    )
    fullrun_parser.add_argument(
        "--pdf-dir", "-d", required=True, help="Directory containing PDF invoices"
    )
    fullrun_parser.add_argument(
        "--report", "-r", default="validation_report.json", help="Output validation report JSON"
    )
    fullrun_parser.add_argument(
        "--extracted-output", "-e", help="Also save extracted invoices to this file"
    )
    fullrun_parser.add_argument("--recursive", action="store_true", help="Process subfolders")
    fullrun_parser.add_argument(
        "--verbose", "-v", action="store_true", help="Enable verbose output"
    )

    # Info command
    info_parser = subparsers.add_parser("info", help="Show information about a PDF")
    info_parser.add_argument("pdf_path", help="Path to the PDF file")
    info_parser.add_argument("--verbose", "-v", action="store_true", help="Enable verbose output")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 1

    if args.command == "extract":
        return cmd_extract(args)
    elif args.command == "validate":
        return cmd_validate(args)
    elif args.command == "full-run":
        return cmd_full_run(args)
    elif args.command == "info":
        return cmd_info(args)

    return 1


if __name__ == "__main__":
    sys.exit(main())
