# Single Agent Evaluation System

## Overview

This system provides a **single comprehensive agent** that evaluates entire SLR papers, allowing you to compare single-agent scores vs multi-agent scores. The single-agent system evaluates all 6 societies' aspects (Title & Abstract, Introduction, Methodology, Results, Discussion, Other Information) but as **one unified agent** instead of 27 specialized agents.

## Files Created

1. **`backend/personas/single_agent_persona.py`**
   - Contains the comprehensive persona for the single evaluation agent
   - Covers all aspects that the multi-agent system evaluates

2. **`backend/main_single_agent.py`**
   - Contains the processing function `start_processing_SLR_pdf_single_agent()`
   - Parses single-agent output to match multi-agent format
   - Returns results in the same structure as multi-agent system

## How to Use

### Switching Between Multi-Agent and Single-Agent Modes

In `flask_app.py`, around **line 88**, you'll find:

```python
# MULTI-AGENT MODE (6 societies, 27 agents total):
raw_result, ocr = start_processing_SLR_pdf(pdf_path, paper_title)

# SINGLE-AGENT MODE (1 comprehensive agent):
# raw_result, ocr = start_processing_SLR_pdf_single_agent(pdf_path, paper_title)
```

**To use Multi-Agent mode:**

- Keep the first line uncommented
- Keep the second line commented

**To use Single-Agent mode:**

- Comment out the first line: `# raw_result, ocr = start_processing_SLR_pdf(pdf_path, paper_title)`
- Uncomment the second line: `raw_result, ocr = start_processing_SLR_pdf_single_agent(pdf_path, paper_title)`

## Output Format

The single-agent system returns results in the **same format** as the multi-agent system:

```python
{
    1: {
        "overall_result": "...",
        "per_agent_result": ["..."]
    },
    2: {...},
    ...
    6: {...}
}
```

This means:

- ✅ **No frontend changes needed** - the same UI displays both modes
- ✅ **Same chat functionality** - SLR-GPT works with both modes
- ✅ **Easy comparison** - results structure is identical

## Key Differences

| Aspect | Multi-Agent | Single-Agent |
|--------|-------------|--------------|
| **Number of Agents** | 27 specialized agents | 1 comprehensive agent |
| **Evaluation Approach** | Distributed across societies | Unified holistic evaluation |
| **Processing Time** | Longer (sequential societies) | Shorter (single evaluation) |
| **Output Format** | Same | Same |
| **Frontend** | Same | Same |

## Progress Updates

The single-agent system uses the same progress manager, so you'll see updates like:

- "Extracting content from the PDF..."
- "Initializing Single Comprehensive Agent..."
- "Creating comprehensive evaluation task..."
- "🔎 Analyzing entire paper with Single Comprehensive Agent - This may take several minutes..."
- "✅ Single Agent Analysis complete! Preparing results⏳..."

## Notes

- The single agent evaluates all 6 societies but provides one unified perspective
- Results are parsed and formatted to match the multi-agent structure
- If parsing fails, a fallback structure ensures the frontend still works
- The single agent uses the same model configuration (GPT-4.1) and tools (ArXiv toolkit)

## Comparison Use Case

To compare single-agent vs multi-agent:

1. Run the same PDF through **multi-agent mode** - save/note the results
2. Switch to **single-agent mode** in `flask_app.py`
3. Run the same PDF again - compare scores and feedback
4. Analyze differences in evaluation depth, consistency, and scores
