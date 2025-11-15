"""Test script for output format auto-detection."""
from backend.output_detector import output_detector


def test_format_detection():
    """Test different query types and their auto-detected formats."""

    test_cases = [
        # Table queries
        {
            "query": "Show me all transactions",
            "expected_format": "table",
            "description": "Listing query"
        },
        {
            "query": "List all customers",
            "expected_format": "table",
            "description": "Listing query"
        },
        # Chart queries
        {
            "query": "Visualize sales over time",
            "expected_format": "chart",
            "description": "Visualization query (time series)"
        },
        {
            "query": "Plot revenue by category",
            "expected_format": "chart",
            "description": "Visualization query (comparison)"
        },
        {
            "query": "Compare transaction amounts by merchant",
            "expected_format": "chart",
            "description": "Comparison query"
        },
        {
            "query": "Show distribution of purchase amounts",
            "expected_format": "chart",
            "description": "Distribution query"
        },
        # Text/summary queries
        {
            "query": "How many transactions are there?",
            "expected_format": "text",
            "description": "Count query"
        },
        {
            "query": "What is the total amount?",
            "expected_format": "text",
            "description": "Aggregation query"
        },
        {
            "query": "Count customers",
            "expected_format": "text",
            "description": "Count query"
        },
    ]

    print("=" * 80)
    print("Testing Output Format Auto-Detection")
    print("=" * 80)

    passed = 0
    failed = 0

    for i, test in enumerate(test_cases, 1):
        query = test["query"]
        expected = test["expected_format"]
        description = test["description"]

        print(f"\n[Test {i}] {description}")
        print(f"Query: '{query}'")

        # Detect format
        result = output_detector.detect_format(query)

        detected_format = result.get("format")
        chart_type = result.get("chart_type")
        reasoning = result.get("reasoning", "")
        confidence = result.get("confidence", 0)

        print(f"Expected: {expected}")
        print(f"Detected: {detected_format}")
        if chart_type:
            print(f"Chart Type: {chart_type}")
        print(f"Reasoning: {reasoning}")
        print(f"Confidence: {confidence:.2f}")

        if detected_format == expected:
            print("Result: PASS")
            passed += 1
        else:
            print("Result: FAIL")
            failed += 1

    print("\n" + "=" * 80)
    print(f"Test Summary: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print("=" * 80)


def test_chart_type_detection():
    """Test specific chart type detection based on data structure."""

    print("\n" + "=" * 80)
    print("Testing Chart Type Detection")
    print("=" * 80)

    # Simulate different data structures
    test_data_structures = [
        {
            "name": "Time series data",
            "data_preview": {
                "columns": ["date", "sales"],
                "row_count": 100,
                "numeric_columns": ["sales"],
                "categorical_columns": [],
                "date_columns": ["date"]
            },
            "query": "Show sales over time",
            "expected_chart": "line"
        },
        {
            "name": "Categorical comparison",
            "data_preview": {
                "columns": ["category", "amount"],
                "row_count": 5,
                "numeric_columns": ["amount"],
                "categorical_columns": ["category"],
                "date_columns": []
            },
            "query": "Compare amounts by category",
            "expected_chart": "bar"
        },
        {
            "name": "Proportions (small dataset)",
            "data_preview": {
                "columns": ["product", "sales"],
                "row_count": 5,
                "numeric_columns": ["sales"],
                "categorical_columns": ["product"],
                "date_columns": []
            },
            "query": "Show pie chart of sales by product",
            "expected_chart": "pie"
        },
        {
            "name": "Distribution",
            "data_preview": {
                "columns": ["amount"],
                "row_count": 1000,
                "numeric_columns": ["amount"],
                "categorical_columns": [],
                "date_columns": []
            },
            "query": "Show distribution of amounts",
            "expected_chart": "histogram"
        },
    ]

    for test in test_data_structures:
        name = test["name"]
        query = test["query"]
        data_preview = test["data_preview"]
        expected = test["expected_chart"]

        print(f"\n[{name}]")
        print(f"Query: '{query}'")
        print(f"Data: {data_preview['columns']}")

        result = output_detector.detect_format(
            query=query,
            data_preview=data_preview
        )

        detected_chart = result.get("chart_type")
        print(f"Expected: {expected}")
        print(f"Detected: {detected_chart}")
        print(f"Result: {'PASS' if detected_chart == expected else 'FAIL'}")

    print("\n" + "=" * 80)


if __name__ == "__main__":
    test_format_detection()
    test_chart_type_detection()
