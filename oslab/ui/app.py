"""Shared Streamlit app for the scheduling, paging, memory, disk and Banker's visualizations.

Run with: streamlit run oslab/ui/app.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

import streamlit as st

from oslab.banker.ui import show as show_banker
from oslab.disk.ui import show as show_disk
from oslab.memory.ui import show as show_memory
from oslab.paging.ui import show as show_paging
from oslab.scheduling.ui import show as show_scheduling
from oslab.sync.ui import show as show_sync

def main():
    st.set_page_config(page_title="OS Algorithms Lab", layout="wide")
    st.title("OS Algorithms Lab")
    st.caption("Interactive visualizations for operating-system algorithms.")

    scheduling_tab, paging_tab, memory_tab, disk_tab, banker_tab, sync_tab= st.tabs(
        ["CPU Scheduling", "Page Replacement", "Memory Allocation", "Disk Scheduling", "Banker's", "Synchronization"])
    with scheduling_tab:
        show_scheduling()
    with paging_tab:
        show_paging()
    with memory_tab:
        show_memory()
    with disk_tab:
        show_disk()
    with banker_tab:
        show_banker()
    with sync_tab:
        show_sync()

    st.caption("Other modules are available from the command line: python cli.py --help")


if __name__ == "__main__":
    main()
