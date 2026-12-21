"""
test_queries.py
=============================================================================
Step 6: Sample Questions & Verification Test Suite
-----------------------------------------------------------------------------
Executes the sample questions against the Text-to-SQL + ChromaDB RAG engine:
1. "Which transformer had the highest load yesterday?"
2. "Show me all overload events this week"
3. "Which line trips most often?"
4. "Is transformer 2 currently near capacity?"
5. "Why did transformer 4 trip on July 31?"
=============================================================================
"""

import json
from rag_engine import answer_question


def run_test_suite():
    test_questions = [
        "Which transformer had the highest load yesterday?",
        "Show me all overload events this week",
        "Which line trips most often?",
        "Is transformer 2 currently near capacity?",
        "Why did transformer 4 trip?"
    ]

    print("=" * 80)
    print("RUNNING SAMPLE QUESTIONS TEST SUITE")
    print("=" * 80)

    for i, q in enumerate(test_questions, start=1):
        print(f"\n[Test {i}] Question: \"{q}\"")
        print("-" * 80)
        try:
            result = answer_question(q)
            print(f"AI Answer:\n{result['answer']}")
            
            if result.get("sql_query"):
                print(f"\nGenerated SQL:\n   {result['sql_query']}")
            
            if result.get("sources"):
                print(f"\nRetrieved Maintenance Logs ({len(result['sources'])} found):")
                for s in result["sources"]:
                    print(f"   - [{s.get('id')}] {s.get('text')}")
                    
        except Exception as e:
            print(f"Error executing test question: {e}")

        print("=" * 80)


if __name__ == "__main__":
    run_test_suite()
