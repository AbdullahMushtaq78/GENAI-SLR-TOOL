import pdfplumber
import os
import re
from camel.tasks import Task
from backend.personas import roles


def extract_content(path: str) -> str:
    from unstructured.partition.pdf import partition_pdf

    elements = partition_pdf(filename=path)
    return "\n".join(element.text for element in elements)


def extract_score(agent_result: str) -> float:
    """Extract the numeric score (out of 5) from an agent's result text."""
    patterns = [
        r'Score\s*[:\s]*\**\s*([\d.]+)\s*/\s*5',
        r'\**([\d.]+)\s*/\s*5\**',
        r'([\d.]+)\s*out\s*of\s*5',
    ]
    for pattern in patterns:
        match = re.search(pattern, agent_result, re.IGNORECASE)
        if match:
            try:
                score = float(match.group(1))
                if 0 <= score <= 5:
                    return score
            except ValueError:
                continue
    return 0.0


def extract_summary(agent_result: str, max_sentences: int = 3) -> str:
    """Extract a brief summary from an agent's detailed result.
    
    Looks for a 'Summarized Feedback' section first; if not found, 
    takes the first meaningful sentences after the score line.
    """
    summary_match = re.search(
        r'Summarized Feedback\s*[:\s]*\**\s*(.+?)(?:\n\n|\n\*\*|$)',
        agent_result, re.IGNORECASE | re.DOTALL
    )
    if summary_match:
        return summary_match.group(1).strip()

    lines = agent_result.strip().split('\n')
    text_lines = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if re.match(r'^[\s\-#*=]+$', stripped):
            continue
        if re.search(r'Score\s*:', stripped, re.IGNORECASE):
            continue
        if re.match(r'^#+\s', stripped):
            continue
        if stripped.startswith('---'):
            continue
        text_lines.append(stripped)
        if len(text_lines) >= max_sentences:
            break

    return ' '.join(text_lines) if text_lines else "No summary available."


def build_overall_summary(per_agent_results: list, society_id: str) -> str:
    """Build a clean overall summary from individual agent results.
    
    Constructs the overview programmatically instead of relying 
    on the CAMEL coordinator's output.
    """
    agent_names = roles.get(society_id, [])
    scores = []
    agent_summaries = []

    for idx, result in enumerate(per_agent_results):
        name = agent_names[idx] if idx < len(agent_names) else f"Agent {idx + 1}"
        score = extract_score(result)
        summary = extract_summary(result)
        scores.append(score)
        agent_summaries.append(
            f"*{name}*\n*Score:{score:.1f}/5*\n*Summarized Feedback*: {summary}\n"
        )

    overall_score = sum(scores) / len(scores) if scores else 0.0

    summary_text = (
        f"## Overall Score: {overall_score:.2f}/5\n"
        f"---\n\n"
        + "\n".join(agent_summaries)
        + "\n---\n"
    )
    return summary_text


def WorkForce_task(paper_title: str, id: str, complete_paper=None) -> Task:
    local_roles = (
        "\n*Score:Y/5*\n*Summarized Feedback*:...\n\n".join([f"*{role}*" for role in roles[id]])
        + "\n*Score:Y/5*\n*Summarized Feedback*:...\n\n"
    )
    return Task(
        id=id,
        # Here's the content relevant to your tasks: {task_content}.
        content=f"""

        #### Paper Title: {paper_title} \n
        - Each agent must ONLY evaluate the specific aspect defined in their own persona. Do NOT evaluate aspects that belong to other agents.
        - Each agent must provide a FULL DETAILED evaluation for their own area, including: Score (out of 5), Evaluation Points, Strengths, Weaknesses, and Suggestions — as described in their persona.
        - Complete paper text is already provided to all agents, just assign them their tasks based on their roles and get their output.
        
        #### After collecting output of all the agents, generate and format the output exactly as following:
        
        ## Overall Score: X/5
        ---
        
        {local_roles}
        
        ---
        #### Overall Feedback: ...
        ---
        
        Replace "Y" with the actual score given by that agent. Replace "..." with the actual feedback provided by the agent.
        And replace "X" with the overall mean score calculated based on the individual scores provided by the agents. Make sure averaged score provided by you is precise.
        Do not create additional agents at all, just use the ones provided to you.
        """,
        # additional_info= f"## Here's the complete paper text: ---\n{complete_paper}\n---"
        additional_info={
            "instructions": "Each agent evaluates ONLY their own assigned area as defined in their persona. They must NOT evaluate or score other agents' areas. Follow the output format exactly as it is and make sure the averaged score for all the agents is precise and accurate!"
        },
    )
