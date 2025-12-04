# agentic_rca/run_similar_faults_tests.py
"""
Runner script to test Fault ID 3 and Fault ID 0 sequentially.
These faults have similar patterns to Fault ID 4 (data_corruption).
"""

import os
import sys
from datetime import datetime

def print_header(title):
    print("\n" + "="*80)
    print(title.center(80))
    print("="*80 + "\n")

def run_test(test_script_name, fault_name):
    """Run a test script and capture results."""
    print_header(f"Running Test: {fault_name}")
    print(f"Executing: {test_script_name}")
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("-"*80 + "\n")
    
    # Import and run the test
    try:
        if test_script_name == "test_fault_3_authentication_failure.py":
            import test_fault_3_authentication_failure
            test_fault_3_authentication_failure.main()
        elif test_script_name == "test_fault_0_stale_cache.py":
            import test_fault_0_stale_cache
            test_fault_0_stale_cache.main()
        
        print(f"\n✓ Test completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        return True
    except Exception as e:
        print(f"\n✗ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    """
    Main runner - executes both tests in sequence.
    """
    print_header("FAULT TESTING SUITE - Similar Pattern Faults")
    print("Testing faults with similar diagnostic patterns to Fault ID 4:")
    print("  - Fault ID 3: authentication_failure")
    print("  - Fault ID 0: stale_cache")
    print("\nBoth should work with improved prompt and tools.")
    print("="*80)
    
    results = {}
    
    # Test 1: Fault ID 3 (authentication_failure)
    print("\n\n")
    print("╔" + "="*78 + "╗")
    print("║" + " TEST 1: FAULT ID 3 - AUTHENTICATION FAILURE ".center(78) + "║")
    print("╚" + "="*78 + "╝")
    results['fault_3'] = run_test(
        "test_fault_3_authentication_failure.py",
        "Fault ID 3: authentication_failure"
    )
    
    # Pause between tests
    print("\n\n" + "-"*80)
    input("Press Enter to continue to next test...")
    print("-"*80 + "\n\n")
    
    # Test 2: Fault ID 0 (stale_cache)
    print("╔" + "="*78 + "╗")
    print("║" + " TEST 2: FAULT ID 0 - STALE CACHE ".center(78) + "║")
    print("╚" + "="*78 + "╝")
    results['fault_0'] = run_test(
        "test_fault_0_stale_cache.py",
        "Fault ID 0: stale_cache"
    )
    
    # Print final summary
    print_header("TESTING SUITE SUMMARY")
    
    print("Results:")
    print(f"  Fault ID 3 (authentication_failure): {'✅ PASS' if results['fault_3'] else '❌ FAIL'}")
    print(f"  Fault ID 0 (stale_cache):            {'✅ PASS' if results['fault_0'] else '❌ FAIL'}")
    
    success_count = sum(results.values())
    total_count = len(results)
    
    print(f"\nOverall: {success_count}/{total_count} tests completed successfully")
    
    if success_count == total_count:
        print("\n🎉 ALL TESTS PASSED! Agent is working well on similar pattern faults.")
    else:
        print("\n⚠️  Some tests need attention. Review output above for details.")
    
    print("\n" + "="*80)

if __name__ == "__main__":
    main()