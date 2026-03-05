"""
Single Agent Processing Module for SLR Evaluation.
This module provides a single comprehensive agent that evaluates entire SLR papers,
allowing comparison with the multi-agent approach.
Follows the same implementation patterns as the multi-agent system.
"""

from backend.config.configs import *
from backend.agents.Agents import create_agent
from backend.utils.utils import extract_content
from backend.utils.progress_manager import progress_manager
from backend.personas.single_agent_persona import SINGLE_AGENT_PERSONA
from camel.tasks import Task
from camel.societies.workforce import Workforce
import re


def create_single_agent_task(paper_title: str) -> Task:
    """
    Create a comprehensive task for the single agent to evaluate the entire SLR.
    Follows the same pattern as WorkForce_task in utils.py
    """
    return Task(
        id="single_agent",
        content=f"""

        #### Paper Title: {paper_title} \n
        - The agent is required to evaluate the paper based on the comprehensive persona provided.
        - Complete paper text is already provided to the agent, just evaluate all six societies based on the persona.
        
        #### After collecting output, generate and format the output exactly as following:
        
        ## Overall Score: X/5
        ---
        
        ### SOCIETY 1: Title & Abstract
        *Score: Y1/5*
        *Summarized Feedback*: [Your detailed evaluation for Title & Abstract]
        
        ### SOCIETY 2: Introduction
        *Score: Y2/5*
        *Summarized Feedback*: [Your detailed evaluation for Introduction]
        
        ### SOCIETY 3: Methodology
        *Score: Y3/5*
        *Summarized Feedback*: [Your detailed evaluation for Methodology]
        
        ### SOCIETY 4: Results
        *Score: Y4/5*
        *Summarized Feedback*: [Your detailed evaluation for Results]
        
        ### SOCIETY 5: Discussion
        *Score: Y5/5*
        *Summarized Feedback*: [Your detailed evaluation for Discussion]
        
        ### SOCIETY 6: Other Information
        *Score: Y6/5*
        *Summarized Feedback*: [Your detailed evaluation for Other Information]
        
        ---
        #### Overall Feedback: [Your comprehensive overall assessment]
        ---
        
        Replace "Y1" through "Y6" with the actual score given for each society (0-5). Replace "[Your detailed evaluation...]" with the actual feedback provided for each society.
        And replace "X" with the overall mean score calculated based on Y1 through Y6. Make sure averaged score provided by you is precise.
        """,
        additional_info={
            "instructions": "Follow the output format exactly as it is. You MUST include all 6 societies with their scores and feedback. Make sure the averaged score for all the societies is precise and accurate!"
        },
    )


def parse_single_agent_output(output_text: str):
    """
    Parse the single agent's output and convert it to the multi-agent format
    so it can be displayed using the same frontend.
    
    Returns a dictionary in the same format as multi-agent results:
    {
        1: {
            "overall_result": "...",
            "per_agent_result": ["..."]
        },
        ...
        6: {...}
    }
    """
    results = {}
    
    # Extract overall score
    overall_match = re.search(r'## Overall Score:\s*([\d.]+)/5', output_text)
    overall_score = overall_match.group(1) if overall_match else "0"
    
    # Society names mapping
    society_names = {
        1: "Title & Abstract",
        2: "Introduction",
        3: "Methodology",
        4: "Results",
        5: "Discussion",
        6: "Other Information"
    }
    
    # Try to extract each society's evaluation with more flexible regex
    # Pattern: ### SOCIETY X: Name\n*Score: Y/5*\n*Summarized Feedback*: ...text...
    # Try multiple patterns to be more flexible
    patterns = [
        # Pattern 1: Exact format with ### SOCIETY X: Name
        r'### SOCIETY (\d+):\s*([^\n\*]+)\s*\n\*Score:\s*([\d.]+)/5\*\s*\n\*Summarized Feedback\*:\s*([^\*]+?)(?=\n### SOCIETY|\n---|\Z)',
        # Pattern 2: More flexible - allows for variations in spacing
        r'###\s*SOCIETY\s*(\d+):\s*([^\n\*]+?)\s*\n\*Score:\s*([\d.]+)/5\*\s*\n\*Summarized Feedback\*:\s*([^\*]+?)(?=\n###|\n---|\Z)',
        # Pattern 3: Handle cases where format might be slightly different
        r'SOCIETY\s*(\d+)[:\s]+([^\n\*]+?)\s*\n.*?\*Score:\s*([\d.]+)/5\*.*?\*Summarized Feedback\*:\s*([^\*]+?)(?=\n(?:###|SOCIETY|\-\-\-))',
    ]
    
    society_matches = []
    for pattern in patterns:
        matches = list(re.finditer(pattern, output_text, re.MULTILINE | re.DOTALL | re.IGNORECASE))
        if matches:
            society_matches = matches
            break
    
    found_societies = set()
    for match in society_matches:
        society_num = int(match.group(1))
        society_name = match.group(2).strip() if match.group(2) else society_names.get(society_num, f"Society {society_num}")
        score = match.group(3)
        feedback = match.group(4).strip()
        
        found_societies.add(society_num)
        
        # Format to match multi-agent structure
        formatted_result = f"""## Overall Score: {score}/5
---

*{society_name}*
*Score: {score}/5*
*Summarized Feedback*: {feedback}

---
#### Overall Feedback: {feedback}
---
"""
        
        results[society_num] = {
            "overall_result": formatted_result,
            "per_agent_result": [feedback]  # Single agent, so one result per society
        }
    
    # Extract overall feedback
    overall_feedback_match = re.search(r'#### Overall Feedback:\s*([^\n]+(?:\n(?!---)[^\n]+)*)', output_text, re.MULTILINE | re.DOTALL)
    overall_feedback = overall_feedback_match.group(1).strip() if overall_feedback_match else ""
    
    # If we didn't find any societies, try alternative parsing
    if not found_societies:
        # Try to find scores in a different format (e.g., just looking for scores near society names)
        for i, society_name in society_names.items():
            # Look for society name followed by score
            pattern = rf'(?:{society_name}|SOCIETY\s*{i})[^\d]*?Score[:\s]*([\d.]+)/5'
            match = re.search(pattern, output_text, re.IGNORECASE)
            if match:
                score = match.group(1)
                # Try to extract feedback after the score
                feedback_pattern = rf'(?:{society_name}|SOCIETY\s*{i})[^\d]*?Score[:\s]*{score}/5[^\*]*?\*[^\*]*?Feedback[^\*]*?:\s*([^\*]+?)(?=\n(?:###|SOCIETY|\-\-\-|\Z))'
                feedback_match = re.search(feedback_pattern, output_text, re.IGNORECASE | re.DOTALL)
                feedback = feedback_match.group(1).strip() if feedback_match else overall_feedback
                
                formatted_result = f"""## Overall Score: {score}/5
---

*{society_name}*
*Score: {score}/5*
*Summarized Feedback*: {feedback}

---
#### Overall Feedback: {feedback}
---
"""
                results[i] = {
                    "overall_result": formatted_result,
                    "per_agent_result": [feedback]
                }
                found_societies.add(i)
    
    # Fill in missing societies with fallback structure (use overall score if available)
    for i in range(1, 7):
        if i not in found_societies:
            # Try to use overall score divided by 6 as a fallback, or use overall_score
            fallback_score = overall_score if overall_score != "0" else "N/A"
            results[i] = {
                "overall_result": f"""## Overall Score: {fallback_score}/5
---

*{society_names[i]}*
*Score: {fallback_score}/5*
*Summarized Feedback*: {overall_feedback if overall_feedback else 'Single agent comprehensive evaluation - see overall feedback below.'}

---
#### Overall Feedback: {overall_feedback if overall_feedback else 'Single agent comprehensive evaluation'}
---
""",
                "per_agent_result": [overall_feedback if overall_feedback else output_text[:500]]
            }
    
    return results


def start_processing_SLR_pdf_single_agent(paper_path: str, paper_title: str):
    """
    Process an SLR PDF using a single comprehensive agent.
    Follows the same implementation pattern as start_processing_SLR_pdf in main.py
    
    Args:
        paper_path: Path to the PDF file
        paper_title: Title of the paper
        
    Returns:
        tuple: (results_dict, ocr_text) in the same format as multi-agent processing
    """
    PAPER_PATH = paper_path
    PAPER_TITLE = paper_title
    
    progress_manager.update_progress("Extracting content from the PDF...")
    ocr = extract_content(path=PAPER_PATH)
    
    progress_manager.update_progress("Initializing Single Comprehensive Agent...")
    
    # Create single agent using the same pattern as create_agent in Agents.py
    agent_name = "SLR_Comprehensive_Evaluation_Agent"
    agent_role = "Comprehensive SLR Evaluator"
    
    # Use create_agent helper to maintain consistency with multi-agent pattern
    single_agent = create_agent(
        name=agent_name,
        role=agent_role,
        persona=SINGLE_AGENT_PERSONA,
        Paper_ocr=ocr
    )
    
    # Create a workforce with single agent (following the same pattern)
    wf = Workforce(description="Single Comprehensive SLR Evaluation Workforce")
    wf.add_single_agent_worker(
        worker=single_agent,
        description=f"{agent_name.replace('_', ' ')} - {agent_role}"
    )
    
    progress_manager.update_progress("Creating comprehensive evaluation task...")
    
    # Create the task using the same pattern as WorkForce_task
    wf_task = create_single_agent_task(paper_title=PAPER_TITLE)
    
    progress_manager.update_progress("🔎 Analyzing entire paper with Single Comprehensive Agent - This may take several minutes...")
    
    # Process the task using workforce (same as multi-agent pattern)
    res = wf.process_task(wf_task)
    
    progress_manager.update_progress("Parsing single agent evaluation results...")
    
    # Parse the output to match multi-agent format
    # The workforce result structure is: res.result (overall) and res.subtasks (individual)
    agent_output = res.result if res.result else ""
    
    # Parse the output to extract individual society evaluations
    results = parse_single_agent_output(agent_output)
    
    # If parsing didn't work well, use the workforce result structure directly
    if not results or len(results) < 6:
        # Create structure from workforce result
        # For single agent, we have one overall result that needs to be split
        for i in range(1, 7):
            results[i] = {
                "overall_result": agent_output,
                "per_agent_result": [agent_output]  # Single agent, so same result
            }
    
    progress_manager.update_progress("✅ Single Agent Analysis complete! Preparing results⏳...")
    
    return results, ocr
