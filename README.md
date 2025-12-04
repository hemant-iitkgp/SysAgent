# SysAgent: An Agentic AI for Autonomous Root Cause Analysis in Microservices

> **Bachelor of Technology Thesis**
> **Institution:** Indian Institute of Technology (IIT) Kharagpur
> **Department:** Computer Science and Engineering
> **Author:** Hemant (Roll No: 22CS30029)
> **Guide:** Prof. Bivas Mitra

---

## Overview

**SysAgent** is an autonomous AI agent designed to perform **Root Cause Analysis (RCA)** in complex, distributed microservice architectures. Built upon the **ReAct (Reason + Act)** framework, SysAgent mimics the investigative workflow of a human Site Reliability Engineer (SRE).

Unlike traditional AIOps tools that rely solely on statistical anomaly detection, SysAgent actively navigates through multi-modal observability data—Metrics, Logs, Distributed Traces, and System Calls—to reason, form hypotheses, and pinpoint the root cause of failures.

## Key Features

* **Autonomous Reasoning:** Uses Large Language Models (LLMs) to iteratively reason about system health rather than just matching patterns.
* **Multi-Modal Observability:** Correlates data from four distinct telemetry sources:
    * **Metrics:** Time-series data (Latency, Error Rate, CPU, Memory).
    * **Logs:** Structured application events (INFO, WARN, ERROR).
    * **Traces:** End-to-end request flows and spans.
    * **System Calls:** Low-level OS kernel interactions via eBPF.
* **ReAct Framework:** Implements a "Thought $\rightarrow$ Action $\rightarrow$ Observation" loop, allowing the agent to dynamically select tools and refine its diagnosis based on new evidence.
* **Expert Knowledge Encoding:** Utilizes prompt engineering to encode expert SRE strategies, such as handling contradictory evidence and performing mandatory dependency checks.

---

## System Architecture

SysAgent is built on a modular layered architecture:

1.  **User Interaction Layer:** The CLI entry point for SRE queries.
2.  **Agent Orchestration Layer:** The core runtime (built with **LangChain**) that connects the LLM (GPT-4-Turbo) to the execution environment.
3.  **Knowledge & Reasoning Layer:** Contains the "SRE Playbook" (prompts) and the static Service Dependency Map.
4.  **Tools Layer:** Intelligent wrappers (using **Pydantic**) that allow the agent to query specific data modalities.
5.  **Data Storage Layer:** In-memory handling of the telemetry dataset using **Pandas**.

---

## How It Works: The ReAct Loop

SysAgent does not simply classify errors; it investigates them. Below is an example of the agent's cognitive loop during a diagnosis:

> **Thought:** "Metrics are high, but I see no application logs. This implies a lower-level issue."
>
> **Action:** Calls the `query_syscalls` tool for the affected service.
>
> **Observation:** Tool returns `ANOMALIES DETECTED: 12`.
>
> **Reasoning:** "This confirms a functional issue invisible to app logs. I must now check dependencies to rule out cascading failures."

---

## Technology Stack

* **Language:** Python
* **LLM Integration:** LangChain, GPT-4-Turbo
* **Data Manipulation:** Pandas
* **Tooling Logic:** Pydantic
* **Environment:** Docker (for the microservice testbed simulation)

---

## Experimental Testbed & Validation

The system was evaluated on a high-fidelity microservice testbed consisting of **20 services** (databases, caches, message queues, and backend services).

### Fault Injection
The agent was tested against a **"Fault Encyclopedia"** of 10 complex scenarios, including:
* Stale Caches (Functional)
* Transaction Deadlocks (Functional)
* Memory Leaks (Non-Functional)
* Disk I/O Saturation (Non-Functional)
* Cascading Timeouts

### Performance
* **Accuracy:** The agent achieved a **40% diagnostic accuracy** on the rigorous test bench.
* **Strengths:** Demonstrated high proficiency in procedural logic (e.g., handling contradictory evidence).
* **Areas for Improvement:** Abstract conceptual reasoning regarding shared physical infrastructure.

---

## Getting Started

### Prerequisites
* Python 3.10+
* OpenAI API Key

### Installation

1.  **Clone the repository**
    ```bash
    git clone [https://github.com/hemant-iitkgp/SysAgent.git](https://github.com/hemant-iitkgp/SysAgent.git)
    cd SysAgent
    ```

2.  **Install dependencies**
    ```bash
    pip install -r agentic_rca/requirements.txt
    ```

3.  **Environment Setup**
    Create a `.env` file in the `agentic_rca` directory:
    ```bash
    OPENAI_API_KEY=your_api_key_here
    ```

4.  **Run the Agent**
    ```bash
    python agentic_rca/src/main.py
    ```

---

## Future Work

1.  **Remediation:** Extending the agent from diagnosis to active remediation (e.g., clearing caches, restarting pods).
2.  **Conceptual Robustness:** Improving prompts to handle "physical" dependencies (like shared disks).
3.  **Self-Correction:** Implementing loops to handle tool execution errors automatically.

---

## Citation

If you use this work, please cite the accompanying thesis:

```text
Hemant. (2025). 
SysAgent: An Agentic AI for Autonomous Root Cause Analysis in Microservice Architectures. 
Bachelor of Technology Thesis, Indian Institute of Technology Kharagpur.
