"""
Zara Intelligence — Phase 6: Demand Forecasting Runner
======================================================
Run from project root:
    python notebooks/05_demand_forecasting.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from forecasting import main

if __name__ == "__main__":
    main()
