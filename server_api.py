import os
import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from browser_use import Agent, Browser, ChatOpenAI, ChatAnthropic, ChatGoogle
from dotenv import load_dotenv
import asyncio

# Load environment variables (API Keys)
load_dotenv()

app = FastAPI(title="Browser-Use API Server")

class TaskRequest(BaseModel):
    task: str
    model_provider: str = "openai"  # openai, anthropic, google
    model_name: Optional[str] = None
    headless: bool = True
    use_persistent_context: bool = False

class ExecutionStep(BaseModel):
    step: int
    thought: Optional[str] = None
    action: str
    status: str
    error: Optional[str] = None

class TaskResponse(BaseModel):
    status: str
    final_result: Optional[str] = None
    execution_log: List[ExecutionStep]
    meta: dict

def get_llm(provider: str, model_name: Optional[str]):
    if provider == "openai":
        return ChatOpenAI(model=model_name or "gpt-4o")
    elif provider == "anthropic":
        return ChatAnthropic(model_name=model_name or "claude-3-5-sonnet-20240620")
    elif provider == "google":
        return ChatGoogle(model=model_name or "gemini-1.5-pro")
    else:
        raise ValueError(f"Unsupported provider: {provider}")

@app.post("/run", response_model=TaskResponse)
async def run_browser_agent(request: TaskRequest):
    browser = None
    try:
        # Initialize LLM
        llm = get_llm(request.model_provider, request.model_name)
        
        # Configure Browser with Stealth Mode
        # browser-use handles stealth by mimicking real user behaviors and fingerprinting
        browser = Browser(
            headless=request.headless,
            disable_security=True, # Often needed for stealth/CAPTCHAs
            # Note: browser-use automatically applies stealth configurations
        )

        # Create Agent
        agent = Agent(
            task=request.task,
            llm=llm,
            browser=browser,
        )

        # Run Task
        print(f"\n🚀 Starting task: {request.task}")
        history = await agent.run()
        
        # Build structured execution log
        execution_log = []
        for i, step in enumerate(history.history, 1):
            # Extract thought and action from model output
            thought = None
            action_str = "Unknown Action"
            
            if step.model_output:
                thought = step.model_output.current_state.thought
                # Convert action object to readable string
                action_str = str(step.model_output.action)
            
            # Print to server console in real-time
            print(f"\n--- Step {i} ---")
            print(f"💭 Thought: {thought}")
            print(f"🎬 Action: {action_str}")

            # Determine status from the result
            status = "success"
            error_msg = None
            
            # Check if any action in the step failed
            if step.result:
                # result is a list of ActionResult
                for r in step.result:
                    if r.error:
                        status = "partial_failure" if status == "success" else status
                        error_msg = r.error

            execution_log.append(ExecutionStep(
                step=i,
                thought=thought,
                action=action_str,
                status=status,
                error=error_msg
            ))
        
        final_result = history.final_result()
        
        # Meta information
        meta = {
            "total_steps": len(history.history),
            "pages_visited": list(set(step.state.url for step in history.history if step.state.url)),
            "had_errors": any(s.status != "success" for s in execution_log)
        }
        
        return TaskResponse(
            status="success" if final_result else "failed",
            final_result=str(final_result) if final_result else None,
            execution_log=execution_log,
            meta=meta
        )

    except Exception as e:
        # Close browser on crash
        if browser:
            await browser.reset()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if browser:
            # Cleanup
            await browser.reset()


if __name__ == "__main__":
    # Start server
    # On Ubuntu, you'd typically run: uvicorn server_api:app --host 0.0.0.0 --port 8000
    uvicorn.run(app, host="0.0.0.0", port=8000)
