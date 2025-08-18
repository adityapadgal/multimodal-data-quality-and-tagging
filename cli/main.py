#!/usr/bin/env python3
"""
DataEngine CLI - Command-line interface for data quality and metadata management
"""

import typer
import json
import csv
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.panel import Panel
from rich.json import JSON
import httpx
import asyncio
from datetime import datetime

# Initialize Typer app and Rich console
app = typer.Typer(
    name="dataengine",
    help="DataEngine CLI - Multimodal Data Quality & Tagging Service",
    add_completion=False
)
console = Console()

# Default API configuration
DEFAULT_API_URL = "http://localhost:8000"
CONFIG_FILE = Path.home() / ".dataengine" / "config.json"


class APIClient:
    """HTTP client for DataEngine API"""
    
    def __init__(self, base_url: str = DEFAULT_API_URL):
        self.base_url = base_url.rstrip('/')
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    async def post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Make POST request to API"""
        url = f"{self.base_url}/api/v1{endpoint}"
        response = await self.client.post(url, json=data)
        response.raise_for_status()
        return response.json()
    
    async def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Make GET request to API"""
        url = f"{self.base_url}/api/v1{endpoint}"
        response = await self.client.get(url, params=params or {})
        response.raise_for_status()
        return response.json()
    
    async def put(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Make PUT request to API"""
        url = f"{self.base_url}/api/v1{endpoint}"
        response = await self.client.put(url, json=data)
        response.raise_for_status()
        return response.json()
    
    async def delete(self, endpoint: str) -> bool:
        """Make DELETE request to API"""
        url = f"{self.base_url}/api/v1{endpoint}"
        response = await self.client.delete(url)
        response.raise_for_status()
        return True


def load_config() -> Dict[str, Any]:
    """Load CLI configuration"""
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text())
        except Exception:
            pass
    return {"api_url": DEFAULT_API_URL}


def save_config(config: Dict[str, Any]):
    """Save CLI configuration"""
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2))


@app.command()
def config(
    api_url: Optional[str] = typer.Option(None, "--api-url", help="Set API URL"),
    show: bool = typer.Option(False, "--show", help="Show current configuration")
):
    """Configure CLI settings"""
    current_config = load_config()
    
    if show:
        console.print(Panel(JSON.from_data(current_config), title="Current Configuration"))
        return
    
    if api_url:
        current_config["api_url"] = api_url
        save_config(current_config)
        console.print(f"✅ API URL set to: {api_url}")
    else:
        console.print("Use --api-url to set the API URL or --show to display current config")


@app.command()
def upload(
    file: str = typer.Argument(..., help="JSON file containing metadata records"),
    batch_size: int = typer.Option(50, "--batch-size", help="Number of records per batch"),
    validate: bool = typer.Option(True, "--validate/--no-validate", help="Run validation after upload")
):
    """Upload metadata from JSON file"""
    
    async def _upload():
        config = load_config()
        
        # Load and validate input file
        try:
            file_path = Path(file)
            if not file_path.exists():
                console.print(f"❌ File not found: {file}")
                raise typer.Exit(1)
            
            data = json.loads(file_path.read_text())
            
            # Handle both single record and array of records
            if isinstance(data, dict):
                records = [data]
            elif isinstance(data, list):
                records = data
            else:
                console.print("❌ Invalid JSON format. Expected object or array of objects.")
                raise typer.Exit(1)
            
        except json.JSONDecodeError as e:
            console.print(f"❌ Invalid JSON: {e}")
            raise typer.Exit(1)
        
        console.print(f"📁 Found {len(records)} records to upload")
        
        async with APIClient(config["api_url"]) as client:
            uploaded_count = 0
            
            with Progress(
                SpinnerColumn(),
                TextColumn("[progress.description]{task.description}"),
                console=console
            ) as progress:
                
                # Process records in batches
                for i in range(0, len(records), batch_size):
                    batch = records[i:i + batch_size]
                    task = progress.add_task(f"Uploading batch {i//batch_size + 1}...", total=None)
                    
                    try:
                        if len(batch) == 1:
                            # Single record upload
                            result = await client.post("/metadata", batch[0])
                            uploaded_count += 1
                        else:
                            # Batch upload
                            result = await client.post("/metadata/batch", batch)
                            uploaded_count += len(result)
                        
                        progress.update(task, description=f"✅ Batch {i//batch_size + 1} uploaded")
                        
                    except httpx.HTTPError as e:
                        progress.update(task, description=f"❌ Batch {i//batch_size + 1} failed")
                        console.print(f"Error uploading batch: {e}")
                        continue
            
            console.print(f"✅ Successfully uploaded {uploaded_count} records")
    
    asyncio.run(_upload())


@app.command()
def query(
    tags: Optional[str] = typer.Option(None, "--tags", help="Tag filters (key:value,key2:value2)"),
    dataset_id: Optional[str] = typer.Option(None, "--dataset", help="Filter by dataset ID"),
    quality_threshold: Optional[float] = typer.Option(None, "--quality", help="Minimum quality score (0.0-1.0)"),
    limit: int = typer.Option(10, "--limit", help="Maximum number of results"),
    output: str = typer.Option("table", "--output", help="Output format: table, json, csv"),
    output_file: Optional[str] = typer.Option(None, "--file", help="Save output to file")
):
    """Query metadata records"""
    
    async def _query():
        config = load_config()
        
        # Build query parameters
        params = {"limit": limit}
        if tags:
            params["tags"] = tags
        if dataset_id:
            params["dataset_id"] = dataset_id
        if quality_threshold is not None:
            params["quality_threshold"] = quality_threshold
        
        async with APIClient(config["api_url"]) as client:
            try:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("Searching metadata..."),
                    console=console
                ) as progress:
                    task = progress.add_task("Querying...", total=None)
                    
                    result = await client.get("/metadata/search/simple", params)
                    
                    progress.update(task, description="✅ Query completed")
                
                records = result.get("results", [])
                total_count = result.get("total_count", 0)
                
                console.print(f"📊 Found {total_count} records (showing {len(records)})")
                
                if not records:
                    return
                
                # Format output
                if output == "json":
                    output_data = json.dumps(records, indent=2, default=str)
                elif output == "csv":
                    output_data = _format_csv(records)
                else:  # table
                    _display_table(records)
                    return
                
                # Save to file or print
                if output_file:
                    Path(output_file).write_text(output_data)
                    console.print(f"💾 Output saved to {output_file}")
                else:
                    console.print(output_data)
                    
            except httpx.HTTPError as e:
                console.print(f"❌ Query failed: {e}")
                raise typer.Exit(1)
    
    asyncio.run(_query())


@app.command()
def validate(
    dataset_id: str = typer.Argument(..., help="Dataset ID to validate"),
    wait: bool = typer.Option(False, "--wait", help="Wait for validation to complete")
):
    """Run quality validation on a dataset"""
    
    async def _validate():
        config = load_config()
        
        async with APIClient(config["api_url"]) as client:
            try:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("Starting validation..."),
                    console=console
                ) as progress:
                    task = progress.add_task("Validating...", total=None)
                    
                    # Trigger validation
                    result = await client.post(f"/quality/validate/dataset/{dataset_id}", {})
                    
                    progress.update(task, description="✅ Validation started")
                
                console.print(f"🔍 Validation started for dataset: {dataset_id}")
                console.print(f"Status: {result.get('status', 'unknown')}")
                
                if wait:
                    console.print("⏳ Waiting for validation to complete...")
                    # In a real implementation, you'd poll for completion
                    await asyncio.sleep(5)  # Simulate waiting
                    console.print("✅ Validation completed (simulated)")
                    
            except httpx.HTTPError as e:
                console.print(f"❌ Validation failed: {e}")
                raise typer.Exit(1)
    
    asyncio.run(_validate())


@app.command()
def report(
    dataset_id: str = typer.Argument(..., help="Dataset ID for quality report"),
    format: str = typer.Option("console", "--format", help="Output format: console, json, html"),
    output_file: Optional[str] = typer.Option(None, "--file", help="Save report to file")
):
    """Generate quality report for a dataset"""
    
    async def _report():
        config = load_config()
        
        async with APIClient(config["api_url"]) as client:
            try:
                with Progress(
                    SpinnerColumn(),
                    TextColumn("Generating report..."),
                    console=console
                ) as progress:
                    task = progress.add_task("Processing...", total=None)
                    
                    report_data = await client.get(f"/quality/report/{dataset_id}")
                    
                    progress.update(task, description="✅ Report generated")
                
                if format == "json":
                    output = json.dumps(report_data, indent=2, default=str)
                elif format == "html":
                    output = _format_html_report(report_data)
                else:  # console
                    _display_report(report_data)
                    return
                
                # Save to file or print
                if output_file:
                    Path(output_file).write_text(output)
                    console.print(f"💾 Report saved to {output_file}")
                else:
                    console.print(output)
                    
            except httpx.HTTPError as e:
                console.print(f"❌ Report generation failed: {e}")
                raise typer.Exit(1)
    
    asyncio.run(_report())


@app.command()
def stats(
    dataset_id: Optional[str] = typer.Option(None, "--dataset", help="Filter by dataset ID")
):
    """Show statistics about tags and data"""
    
    async def _stats():
        config = load_config()
        
        async with APIClient(config["api_url"]) as client:
            try:
                params = {}
                if dataset_id:
                    params["dataset_id"] = dataset_id
                
                with Progress(
                    SpinnerColumn(),
                    TextColumn("Collecting statistics..."),
                    console=console
                ) as progress:
                    task = progress.add_task("Processing...", total=None)
                    
                    stats_data = await client.get("/metadata/stats/tags", params)
                    
                    progress.update(task, description="✅ Statistics collected")
                
                _display_stats(stats_data, dataset_id)
                
            except httpx.HTTPError as e:
                console.print(f"❌ Failed to get statistics: {e}")
                raise typer.Exit(1)
    
    asyncio.run(_stats())


def _display_table(records: List[Dict[str, Any]]):
    """Display records in a table format"""
    if not records:
        return
    
    table = Table(title="Metadata Records")
    table.add_column("ID", style="cyan", no_wrap=True)
    table.add_column("Dataset ID", style="magenta")
    table.add_column("File Path", style="green")
    table.add_column("Tags", style="yellow")
    table.add_column("Created", style="blue")
    
    for record in records:
        tags_str = ", ".join([f"{k}:{v}" for k, v in record.get("tags", {}).items()][:3])
        if len(record.get("tags", {})) > 3:
            tags_str += "..."
        
        created_at = record.get("created_at", "")
        if created_at:
            try:
                dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                created_at = dt.strftime("%Y-%m-%d %H:%M")
            except:
                pass
        
        table.add_row(
            str(record.get("id", ""))[:8] + "...",
            record.get("dataset_id", ""),
            record.get("file_path", "")[-50:] if len(record.get("file_path", "")) > 50 else record.get("file_path", ""),
            tags_str,
            created_at
        )
    
    console.print(table)


def _format_csv(records: List[Dict[str, Any]]) -> str:
    """Format records as CSV"""
    if not records:
        return ""
    
    import io
    output = io.StringIO()
    
    # Get all unique fields
    all_fields = set()
    for record in records:
        all_fields.update(record.keys())
        if "tags" in record:
            for tag_key in record["tags"].keys():
                all_fields.add(f"tag_{tag_key}")
    
    all_fields = sorted(all_fields)
    
    writer = csv.DictWriter(output, fieldnames=all_fields)
    writer.writeheader()
    
    for record in records:
        row = record.copy()
        # Flatten tags
        if "tags" in record:
            for tag_key, tag_value in record["tags"].items():
                row[f"tag_{tag_key}"] = tag_value
            del row["tags"]
        
        # Convert complex objects to strings
        for key, value in row.items():
            if isinstance(value, (dict, list)):
                row[key] = json.dumps(value)
        
        writer.writerow(row)
    
    return output.getvalue()


def _display_report(report_data: Dict[str, Any]):
    """Display quality report in console format"""
    dataset_id = report_data.get("dataset_id", "Unknown")
    
    console.print(Panel(f"Quality Report for Dataset: {dataset_id}", style="bold blue"))
    
    # Summary statistics
    summary = report_data.get("quality_summary", {})
    if summary:
        table = Table(title="Quality Summary")
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="green")
        
        table.add_row("Total Records", str(summary.get("total_records", 0)))
        table.add_row("Valid Records", str(summary.get("valid_records", 0)))
        table.add_row("Invalid Records", str(summary.get("invalid_records", 0)))
        table.add_row("Validity Rate", f"{summary.get('validity_rate', 0):.1%}")
        table.add_row("Avg Completeness", f"{summary.get('avg_completeness_score', 0):.3f}")
        table.add_row("Avg Accuracy", f"{summary.get('avg_accuracy_score', 0):.3f}")
        table.add_row("Avg Consistency", f"{summary.get('avg_consistency_score', 0):.3f}")
        table.add_row("Overall Score", f"{summary.get('avg_overall_score', 0):.3f}")
        
        console.print(table)
    
    # Validation issues
    validation_summary = report_data.get("validation_summary", {})
    if validation_summary:
        console.print("\n[bold red]Top Validation Issues:[/bold red]")
        
        error_types = validation_summary.get("error_types", {})
        for rule_name, count in list(error_types.items())[:5]:
            console.print(f"  • {rule_name}: {count} errors")
        
        warning_types = validation_summary.get("warning_types", {})
        if warning_types:
            console.print("\n[bold yellow]Top Warnings:[/bold yellow]")
            for rule_name, count in list(warning_types.items())[:5]:
                console.print(f"  • {rule_name}: {count} warnings")
    
    # Recommendations
    recommendations = report_data.get("recommendations", [])
    if recommendations:
        console.print("\n[bold green]Recommendations:[/bold green]")
        for i, rec in enumerate(recommendations, 1):
            console.print(f"  {i}. {rec}")


def _format_html_report(report_data: Dict[str, Any]) -> str:
    """Format report as HTML"""
    dataset_id = report_data.get("dataset_id", "Unknown")
    
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <title>Quality Report - {dataset_id}</title>
        <style>
            body {{ font-family: Arial, sans-serif; margin: 20px; }}
            .header {{ background-color: #f0f0f0; padding: 20px; border-radius: 5px; }}
            .metric {{ display: inline-block; margin: 10px; padding: 10px; background-color: #e8f4fd; border-radius: 3px; }}
            .recommendations {{ background-color: #f9f9f9; padding: 15px; border-left: 4px solid #4CAF50; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>Quality Report for Dataset: {dataset_id}</h1>
            <p>Generated at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
        </div>
    """
    
    # Add summary metrics
    summary = report_data.get("quality_summary", {})
    if summary:
        html += "<h2>Quality Summary</h2><div>"
        for key, value in summary.items():
            if isinstance(value, float):
                value = f"{value:.3f}"
            html += f'<div class="metric"><strong>{key.replace("_", " ").title()}:</strong> {value}</div>'
        html += "</div>"
    
    # Add recommendations
    recommendations = report_data.get("recommendations", [])
    if recommendations:
        html += '<div class="recommendations"><h2>Recommendations</h2><ul>'
        for rec in recommendations:
            html += f"<li>{rec}</li>"
        html += "</ul></div>"
    
    html += "</body></html>"
    return html


def _display_stats(stats_data: Dict[str, Any], dataset_id: Optional[str]):
    """Display statistics in console format"""
    title = f"Statistics for Dataset: {dataset_id}" if dataset_id else "Global Statistics"
    console.print(Panel(title, style="bold blue"))
    
    # Tag key statistics
    tag_keys = stats_data.get("tag_keys", {})
    if tag_keys:
        table = Table(title="Most Common Tag Keys")
        table.add_column("Tag Key", style="cyan")
        table.add_column("Count", style="green")
        
        for key, count in list(tag_keys.items())[:10]:
            table.add_row(key, str(count))
        
        console.print(table)
    
    # Tag value statistics
    tag_values = stats_data.get("tag_values", {})
    if tag_values:
        table = Table(title="Most Common Tag Values")
        table.add_column("Tag:Value", style="cyan")
        table.add_column("Count", style="green")
        
        for tag_value, count in list(tag_values.items())[:15]:
            table.add_row(tag_value, str(count))
        
        console.print(table)


if __name__ == "__main__":
    app()
