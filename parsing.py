import dataclasses
import json
import sys
from enum import Enum
from pathlib import Path
from typing import List

class TestStatus(Enum):
    """The test status enum."""
    PASSED = 1
    FAILED = 2
    SKIPPED = 3
    ERROR = 4

@dataclasses.dataclass
class TestResult:
    """The test result dataclass."""
    name: str
    status: TestStatus

### DO NOT MODIFY THE CODE ABOVE ###
### Implement the parsing logic below ###

def parse_test_output(stdout_content: str, stderr_content: str) -> List[TestResult]:
    """
    Parse Maven Surefire JUnit 5 test output and extract test results.

    Parses both Surefire XML reports (if available) and Maven console output.
    The console output contains lines like:
      [INFO] Tests run: 5, Failures: 1, Errors: 1, Skipped: 0
    And individual test results appear in stderr like:
      testMethodName()  Time elapsed: 0.01 s  <<< FAILURE!
      testMethodName()  Time elapsed: 0.01 s  <<< ERROR!
    """
    import os
    import re
    import xml.etree.ElementTree as ET

    results: List[TestResult] = []
    seen: set = set()

    # Strategy 1: Parse Surefire XML reports (most reliable)
    surefire_dir = '/app/target/surefire-reports'
    if os.path.isdir(surefire_dir):
        for filename in sorted(os.listdir(surefire_dir)):
            if filename.endswith('.xml'):
                filepath = os.path.join(surefire_dir, filename)
                try:
                    tree = ET.parse(filepath)
                    root = tree.getroot()
                    for testcase in root.iter('testcase'):
                        classname = testcase.get('classname', '')
                        methodname = testcase.get('name', '')
                        name = f"{classname}.{methodname}" if classname else methodname

                        if name in seen:
                            continue
                        seen.add(name)

                        if testcase.find('failure') is not None:
                            status = TestStatus.FAILED
                        elif testcase.find('error') is not None:
                            status = TestStatus.ERROR
                        elif testcase.find('skipped') is not None:
                            status = TestStatus.SKIPPED
                        else:
                            status = TestStatus.PASSED

                        results.append(TestResult(name=name, status=status))
                except ET.ParseError:
                    continue

    # Strategy 2: Fallback to parsing console output if no XML reports found
    if not results:
        combined = stdout_content + '\n' + stderr_content

        # Match individual test method results from Maven output
        # Patterns: methodName() ... <<< FAILURE! or <<< ERROR!
        for line in combined.splitlines():
            # Match lines like: testMethodName()  Time elapsed: ... <<< FAILURE!
            m = re.match(r'\s*(\w+)\(\)\s+Time elapsed:.*<<<\s+(FAILURE|ERROR)!', line)
            if m:
                method = m.group(1)
                kind = m.group(2)
                if method not in seen:
                    seen.add(method)
                    status = TestStatus.FAILED if kind == 'FAILURE' else TestStatus.ERROR
                    results.append(TestResult(name=method, status=status))

        # Also look for JUnit5 vintage/platform output patterns
        for line in combined.splitlines():
            m = re.match(r'\[ERROR\]\s+(\w+)\s+--\s+Time elapsed:.*<<<\s+(FAILURE|ERROR)!', line)
            if m:
                method = m.group(1)
                kind = m.group(2)
                if method not in seen:
                    seen.add(method)
                    status = TestStatus.FAILED if kind == 'FAILURE' else TestStatus.ERROR
                    results.append(TestResult(name=method, status=status))

    # Sort for consistent output
    results.sort(key=lambda r: r.name)
    return results

### Implement the parsing logic above ###
### DO NOT MODIFY THE CODE BELOW ###

def export_to_json(results: List[TestResult], output_path: Path) -> None:
    json_results = {
        'tests': [
            {'name': result.name, 'status': result.status.name} for result in results
        ]
    }
    with open(output_path, 'w') as f:
        json.dump(json_results, f, indent=2)

def main(stdout_path: Path, stderr_path: Path, output_path: Path) -> None:
    with open(stdout_path) as f:
        stdout_content = f.read()
    with open(stderr_path) as f:
        stderr_content = f.read()

    results = parse_test_output(stdout_content, stderr_content)
    export_to_json(results, output_path)

if __name__ == '__main__':
    if len(sys.argv) != 4:
        print('Usage: python parsing.py <stdout_file> <stderr_file> <output_json>')
        sys.exit(1)

    main(Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]))
