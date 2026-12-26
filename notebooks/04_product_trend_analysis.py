"""
Zara Intelligence — Phase 5: Product Trend Analysis Runner
===========================================================
Run from project root:
    python notebooks/04_product_trend_analysis.py
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from product_trends import main

if __name__ == "__main__":
    main()
