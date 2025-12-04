#!/bin/bash
# agentic_rca/run_medium_faults_tests.sh
# Run all medium-difficulty fault tests sequentially

echo "================================"
echo "MEDIUM FAULTS TESTING SUITE"
echo "================================"
echo ""
echo "Running 4 tests:"
echo "1. Fault ID 8: thread_pool_exhaustion"
echo "2. Fault ID 5: disk_io_saturation"
echo "3. Fault ID 1: transaction_deadlock"
echo "4. Fault ID 2: api_version_mismatch"
echo ""
echo "Press Ctrl+C to cancel, Enter to start..."
read

echo ""
echo "========================================"
echo "TEST 1/4: Fault ID 8 (Thread Pool)"
echo "========================================"
python test_fault_8_thread_pool_exhaustion.py
echo ""
echo "Test 1 complete. Press Enter for next test..."
read

echo ""
echo "========================================"
echo "TEST 2/4: Fault ID 5 (Disk I/O)"
echo "========================================"
python test_fault_5_disk_io_saturation.py
echo ""
echo "Test 2 complete. Press Enter for next test..."
read

echo ""
echo "========================================"
echo "TEST 3/4: Fault ID 1 (Deadlock)"
echo "========================================"
python test_fault_1_transaction_deadlock.py
echo ""
echo "Test 3 complete. Press Enter for next test..."
read

echo ""
echo "========================================"
echo "TEST 4/4: Fault ID 2 (API Mismatch)"
echo "========================================"
python test_fault_2_api_version_mismatch.py

echo ""
echo "========================================"
echo "ALL TESTS COMPLETE!"
echo "========================================"