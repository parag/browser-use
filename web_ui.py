import asyncio
import os
import gradio as gr
from browser_use import Agent, Browser, ChatOpenAI
from dotenv import load_dotenv

load_dotenv()

async def run_browser_task(task, api_key, model_name, headless):
    if not api_key:
        return "Error: API Key is required.", None
    
    os.environ["OPENAI_API_KEY"] = api_key
    
    # Initialize objects
    browser = Browser(headless=headless)
    llm = ChatOpenAI(model=model_name)
    agent = Agent(task=task, llm=llm, browser=browser)
    
    history = []
    
    # We use a custom loop to capture steps if we wanted real-time, 
    # but for simplicity in this demo, we'll run and then show the results.
    # To show real-time, we would need to yield from the function.
    
    result_list = await agent.run()
    
    final_output = str(result_list.final_result())
    
    # Extract screenshots and steps for display
    steps_html = "<div style='display: flex; flex-direction: column; gap: 20px;'>"
    for i, step in enumerate(result_list.history):
        action = step.model_output.current_state.next_goal if step.model_output else "Action"
        screenshot = step.state.screenshot
        
        steps_html += f"""
        <div style='border: 1px solid #ddd; padding: 10px; border-radius: 8px;'>
            <h3>Step {i+1}: {action}</h3>
            <p><strong>URL:</strong> {step.state.url}</p>
            <img src='data:image/png;base64,{screenshot}' style='max-width: 100%; border-radius: 4px;' />
        </div>
        """
    steps_html += "</div>"
    
    return final_output, steps_html

def create_ui():
    with gr.Blocks(title="Browser-Use Web Console", theme=gr.themes.Soft()) as demo:
        gr.Markdown("# 🌐 Browser-Use Web Console")
        gr.Markdown("Directly command your browser and see every step it takes.")
        
        with gr.Row():
            with gr.Column(scale=1):
                api_key = gr.Textbox(label="OpenAI API Key", type="password", value=os.getenv("OPENAI_API_KEY", ""))
                model = gr.Dropdown(choices=["gpt-4o", "gpt-4o-mini"], label="Model", value="gpt-4o")
                task = gr.Textbox(label="Task Description", placeholder="e.g. Find the price of Bitcoin on Coinbase", lines=5)
                headless = gr.Checkbox(label="Run Headless", value=True)
                run_btn = gr.Button("🚀 Run Agent", variant="primary")
            
            with gr.Column(scale=2):
                with gr.Tabs():
                    with gr.TabItem("Final Result"):
                        output_text = gr.Textbox(label="Final Answer", lines=10)
                    with gr.TabItem("Visual Steps"):
                        steps_display = gr.HTML(label="Execution History")
        
        run_btn.click(
            fn=run_browser_task,
            inputs=[task, api_key, model, headless],
            outputs=[output_text, steps_display]
        )
        
    return demo

if __name__ == "__main__":
    demo = create_ui()
    demo.launch(server_name="0.0.0.0", server_port=7860)
