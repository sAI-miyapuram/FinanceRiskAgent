"""Latency and Performance evaluation for Finance Risk Review Agent."""

import json
import os
import sys
import sqlite3
from pathlib import Path
from rich.console import Console
from rich.table import Table

console = Console()
DB_PATH = "mcp.db"


def analyze_latency():
    """Query audit logs to analyze tool performance."""
    if not os.path.exists(DB_PATH):
        console.print(f"[red]❌ Database not found at {DB_PATH}[/red]")
        return
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Tool-level latency analysis
    cursor.execute("""
        SELECT 
            tool_name, 
            COUNT(*) as calls, 
            AVG(latency_ms) as avg_latency, 
            MIN(latency_ms) as min_latency, 
            MAX(latency_ms) as max_latency
        FROM tool_calls 
        GROUP BY tool_name
        ORDER BY avg_latency DESC
    """)
    rows = cursor.fetchall()
    
    table = Table(title="MCP Tool Latency Analysis (ms)")
    table.add_column("Tool")
    table.add_column("Calls")
    table.add_column("Avg")
    table.add_column("Min")
    table.add_column("Max")
    
    for row in rows:
        table.add_row(
            row[0], 
            str(row[1]), 
            f"{row[2]:.2f}", 
            str(row[3]), 
            str(row[4])
        )
    
    console.print(table)
    
    # Run-level latency analysis
    cursor.execute("""
        SELECT 
            run_id, 
            SUM(latency_ms) as total_latency,
            COUNT(tool_name) as tool_count,
            MIN(created_at) as started_at
        FROM tool_calls
        GROUP BY run_id
        ORDER BY started_at DESC
        LIMIT 10
    """)
    run_rows = cursor.fetchall()
    
    run_table = Table(title="Recent Agent Run performance")
    run_table.add_column("Run ID")
    run_table.add_column("Total Latency (ms)")
    run_table.add_column("Tool Calls")
    
    for row in run_rows:
        run_table.add_row(row[0], f"{row[1]:,}", str(row[2]))
        
    console.print(run_table)
    conn.close()


if __name__ == "__main__":
    analyze_latency()
