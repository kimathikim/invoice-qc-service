"""
Command-line interface for invoice extraction.

Usage:
    # Extract single PDF
    python -m src.extractor.cli extract invoice.pdf -o output.json

    # Process folder of PDFs
    python -m src.extractor.cli batch ./invoices/ -o results.json

    # Extract with verbose output
    python -m src.extractor.cli extract invoice.pdf -v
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

console = Console()


def setup_logging(verbose: bool = False) -> None:
    """Configure logging based on verbosity"""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler()],
    )


def cmd_extract(args: argparse.Namespace) -> int:
    """Extract invoice data from a single PDF file."""
    setup_logging(args.verbose)

    pdf_path = Path(args.pdf_path)

    if not pdf_path.exists():
        console.print(f"[red]Error:[/red] File not found: {pdf_path}")
        return 1

    extractor = InvoiceExtractor()

    console.print(f"[blue]Extracting:[/blue] {pdf_path}")

    result = extractor.extract(pdf_path)

    # Build output
    output_data = extractor.extract_to_dict(pdf_path)

    # Format JSON
    indent = 2 if args.pretty else None
    json_output = json.dumps(output_data, indent=indent, ensure_ascii=False, default=str)

    if args.output:
        Path(args.output).write_text(json_output, encoding="utf-8")
        console.print(f"[green]✓[/green] Output saved to: {args.output}")
    else:
        console.print(json_output)


    if result.is_valid:
        console.print("\n[green]✓ Extraction successful[/green]")
        console.print(f"  Confidence: {result.extraction_metadata.get('confidence_score', 0):.0%}")
    else:
        console.print("\n[yellow]⚠ Extraction completed with errors[/yellow]")
        for error in result.errors:
            console.print(f"  [red]• {error}[/red]")

    if result.warnings:
        for warning in result.warnings:
            console.print(f"  [yellow]• {warning}[/yellow]")

    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    """Process all PDFs in a folder and output structured JSON."""
    setup_logging(args.verbose)

    folder_path = Path(args.folder_path)

    if not folder_path.exists():
        console.print(f"[red]Error:[/red] Folder not found: {folder_path}")
        return 1

    if not folder_path.is_dir():
        console.print(f"[red]Error:[/red] Not a directory: {folder_path}")
        return 1

    processor = BatchProcessor()

    console.print(f"[blue]Processing folder:[/blue] {folder_path}")
    if args.recursive:
        console.print("  (including subfolders)")

    result = processor.process_folder(folder_path, recursive=args.recursive)

    # Save results
    output_path = Path(args.output)
    if args.simple:
        processor.save_simple_results(result, output_path)
    else:
        processor.save_results(result, output_path)

    # Print summary table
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
    table.add_row("Output File", str(output_path))

    console.print(table)

    # Print errors if any
    if result.errors:
        console.print("\n[yellow]Files with errors:[/yellow]")
        for file_path, errors in result.errors.items():
            console.print(f"  [red]{Path(file_path).name}[/red]")
            for error in errors:
                console.print(f"    • {error}")

    return 0


def cmd_info(args: argparse.Namespace) -> int:
    """Show information about a PDF without full extraction."""
    setup_logging(args.verbose)

    pdf_path = Path(args.pdf_path)

    if not pdf_path.exists():
        console.print(f"[red]Error:[/red] File not found: {pdf_path}")
        return 1

    from src.extractor.text_extractor import PDFTextExtractor

    extractor = PDFTextExtractor()
    doc = extractor.extract(pdf_path)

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
        description="Extract structured data from invoice PDFs",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python -m src.extractor.cli extract invoice.pdf -o output.json
  python -m src.extractor.cli batch ./invoices/ -o results.json
  python -m src.extractor.cli info invoice.pdf -v
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Extract command
    extract_parser = subparsers.add_parser(
        "extract", help="Extract invoice data from a single PDF file"
    )
    extract_parser.add_argument("pdf_path", help="Path to the PDF file to extract")
    extract_parser.add_argument("-o", "--output", help="Output JSON file path (default: stdout)")
    extract_parser.add_argument(
        "-v", "--verbose", action="store_true", help="Enable verbose output"
    )
    extract_parser.add_argument(
        "--pretty", action="store_true", default=True, help="Pretty print JSON output"
    )
    extract_parser.add_argument("--compact", action="store_true", help="Compact JSON output")

    # Batch command
    batch_parser = subparsers.add_parser("batch", help="Process all PDFs in a folder")
    batch_parser.add_argument("folder_path", help="Path to folder containing PDF files")
    batch_parser.add_argument(
        "-o",
        "--output",
        default="extracted_invoices.json",
        help="Output JSON file path (default: extracted_invoices.json)",
    )
    batch_parser.add_argument(
        "-r", "--recursive", action="store_true", help="Process subfolders recursively"
    )
    batch_parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose output")
    batch_parser.add_argument(
        "-s",
        "--simple",
        action="store_true",
        help="Output simple format (just invoice array)",
    )

    # Info command
    info_parser = subparsers.add_parser(
        "info", help="Show information about a PDF without full extraction"
    )
    info_parser.add_argument("pdf_path", help="Path to the PDF file")
    info_parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose output")

    args = parser.parse_args()

    if args.command is None:
        parser.print_help()
        return 1

    # Handle --compact flag for extract
    if args.command == "extract" and args.compact:
        args.pretty = False

    if args.command == "extract":
        return cmd_extract(args)
    elif args.command == "batch":
        return cmd_batch(args)
    elif args.command == "info":
        return cmd_info(args)

    return 1


if __name__ == "__main__":
    sys.exit(main())
