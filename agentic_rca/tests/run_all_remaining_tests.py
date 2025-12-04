# run_all_remaining_tests.py
"""
Batch test script to run all remaining fault tests and generate summary report.
"""

import subprocess
import os
from datetime import datetime

# Test configuration
TESTS = [
    {
        'id': 6,
        'name': 'memory_leak',
        'script': 'test_fault_6_memory_leak.py',
        'difficulty': 'Medium',
        'expected_pattern': 'memory leak'
    },
    {
        'id': 7,
        'name': 'data_race_condition',
        'script': 'test_fault_7_data_race_condition.py',
        'difficulty': 'Hard',
        'expected_pattern': 'race condition'
    },
    {
        'id': 0,
        'name': 'stale_cache',
        'script': 'test_fault_0_stale_cache.py',
        'difficulty': 'Easy',
        'expected_pattern': 'stale cache'
    },
    {
        'id': 3,
        'name': 'authentication_failure',
        'script': 'test_fault_3_authentication_failure.py',
        'difficulty': 'Easy',
        'expected_pattern': 'authentication'
    }
]

def run_test(test):
    """Run a single test and capture results."""
    print("\n" + "="*80)
    print(f"RUNNING TEST: Fault {test['id']} - {test['name']}")
    print("="*80)
    
    try:
        result = subprocess.run(
            ['python', test['script']],
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout per test
        )
        
        return {
            'test': test,
            'success': result.returncode == 0,
            'stdout': result.stdout,
            'stderr': result.stderr
        }
    except subprocess.TimeoutExpired:
        return {
            'test': test,
            'success': False,
            'stdout': '',
            'stderr': 'Test timed out after 5 minutes'
        }
    except Exception as e:
        return {
            'test': test,
            'success': False,
            'stdout': '',
            'stderr': str(e)
        }

def analyze_result(result):
    """Analyze test output to determine pass/fail."""
    output = result['stdout'].lower()
    test = result['test']
    
    # Check if correct service identified
    service_identified = False
    if f"fault {test['id']}" in output or test['name'] in output:
        service_identified = True
    
    # Check if pattern identified
    pattern_identified = test['expected_pattern'].lower() in output
    
    # Check for "Accuracy" section
    accuracy_section = "accuracy" in output and "identified" in output
    
    return {
        'test_id': test['id'],
        'test_name': test['name'],
        'difficulty': test['difficulty'],
        'ran_successfully': result['success'],
        'service_identified': service_identified,
        'pattern_identified': pattern_identified,
        'has_accuracy_metrics': accuracy_section,
        'full_output': result['stdout']
    }

def generate_summary_report(results):
    """Generate a comprehensive summary report."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    report_file = f"test_results_summary_{timestamp}.txt"
    
    with open(report_file, 'w') as f:
        f.write("="*80 + "\n")
        f.write("COMPREHENSIVE TEST RESULTS SUMMARY\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("="*80 + "\n\n")
        
        # Overall statistics
        total_tests = len(results)
        successful_runs = sum(1 for r in results if r['ran_successfully'])
        services_correct = sum(1 for r in results if r['service_identified'])
        patterns_correct = sum(1 for r in results if r['pattern_identified'])
        
        f.write("OVERALL STATISTICS:\n")
        f.write(f"  Total Tests Run: {total_tests}\n")
        f.write(f"  Successful Executions: {successful_runs}/{total_tests} ({successful_runs/total_tests*100:.1f}%)\n")
        f.write(f"  Correct Service ID: {services_correct}/{total_tests} ({services_correct/total_tests*100:.1f}%)\n")
        f.write(f"  Correct Pattern ID: {patterns_correct}/{total_tests} ({patterns_correct/total_tests*100:.1f}%)\n\n")
        
        # By difficulty
        f.write("\nRESULTS BY DIFFICULTY:\n")
        for difficulty in ['Easy', 'Medium', 'Hard']:
            difficulty_tests = [r for r in results if r['difficulty'] == difficulty]
            if difficulty_tests:
                correct = sum(1 for r in difficulty_tests if r['service_identified'] and r['pattern_identified'])
                f.write(f"  {difficulty}: {correct}/{len(difficulty_tests)} correct\n")
        
        # Individual test results
        f.write("\n" + "="*80 + "\n")
        f.write("INDIVIDUAL TEST RESULTS:\n")
        f.write("="*80 + "\n\n")
        
        for result in results:
            f.write(f"Fault {result['test_id']}: {result['test_name']} ({result['difficulty']})\n")
            f.write(f"  Execution: {'✓' if result['ran_successfully'] else '✗'}\n")
            f.write(f"  Service ID: {'✓' if result['service_identified'] else '✗'}\n")
            f.write(f"  Pattern ID: {'✓' if result['pattern_identified'] else '✗'}\n")
            f.write(f"  Overall: {'PASS' if result['service_identified'] and result['pattern_identified'] else 'FAIL'}\n")
            f.write("\n")
        
        # Full outputs
        f.write("\n" + "="*80 + "\n")
        f.write("DETAILED TEST OUTPUTS:\n")
        f.write("="*80 + "\n\n")
        
        for result in results:
            f.write(f"\n{'='*80}\n")
            f.write(f"FAULT {result['test_id']}: {result['test_name']}\n")
            f.write(f"{'='*80}\n\n")
            f.write(result['full_output'])
            f.write("\n\n")
    
    print(f"\n✓ Summary report saved to: {report_file}")
    return report_file

def main():
    """Main execution function."""
    print("\n" + "="*80)
    print("BATCH TEST EXECUTION - REMAINING FAULTS")
    print("="*80)
    print(f"\nTotal tests to run: {len(TESTS)}")
    print("Estimated time: 15-20 minutes\n")
    
    input("Press Enter to start testing...")
    
    results = []
    
    # Run each test
    for i, test in enumerate(TESTS, 1):
        print(f"\n[{i}/{len(TESTS)}] Starting test for Fault {test['id']}...")
        result = run_test(test)
        analysis = analyze_result(result)
        results.append(analysis)
        
        # Print immediate result
        status = "✓ PASS" if analysis['service_identified'] and analysis['pattern_identified'] else "✗ FAIL"
        print(f"[{i}/{len(TESTS)}] Fault {test['id']} - {status}")
    
    # Generate summary report
    print("\n" + "="*80)
    print("ALL TESTS COMPLETE - GENERATING REPORT")
    print("="*80)
    
    report_file = generate_summary_report(results)
    
    # Print quick summary to console
    print("\n" + "="*80)
    print("QUICK SUMMARY")
    print("="*80)
    total = len(results)
    passed = sum(1 for r in results if r['service_identified'] and r['pattern_identified'])
    print(f"Overall: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    print(f"\nDetailed report: {report_file}")
    print("="*80 + "\n")

if __name__ == "__main__":
    main()