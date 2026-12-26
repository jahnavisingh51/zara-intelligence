"""
Zara Intelligence — Phase 4: Customer Segmentation Runner
==========================================================
Thin runner script. All logic lives in src/segmentation.py.
Run from project root:
    python notebooks/03_customer_segmentation.py
"""

import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from segmentation import main

if __name__ == "__main__":
    rfm = main()
