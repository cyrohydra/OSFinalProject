"""Shared Streamlit app for the available paging and disk visualizations.

Run with: streamlit run oslab/ui/app.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st

from oslab.disk.ui import show as show_disk
from oslab.paging.ui import show as show_paging


def main():
    st.set_page_config(page_title="OS Algorithms Lab", layout="wide")
    st.title("OS Algorithms Lab")
    st.caption("Interactive visualizations for operating-system algorithms.")

    paging_tab, disk_tab = st.tabs(["Page Replacement", "Disk Scheduling"])
    with paging_tab:
        show_paging()
    with disk_tab:
        show_disk()

    st.caption("Other modules are available from the command line: python cli.py --help")


if __name__ == "__main__":
    main()
