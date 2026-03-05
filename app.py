import gradio as gr
import json
from pathlib import Path
from utils.ai_analyzer import analyze_resume_with_openai
from config.settings import ALLOWED_EXTENSIONS

# Global state
resume_text_state = ""
analysis_result_state = None


def process_resume_file(file_obj):
    if file_obj is None:
        return "❌ Please upload a resume file", ""

    try:
        # file_obj is a filepath string from Gradio's File component
        file_path = Path(file_obj)
        file_ext = file_path.suffix.lower()

        if file_ext not in ALLOWED_EXTENSIONS:
            return f"❌ Unsupported file format. Supported: {', '.join(ALLOWED_EXTENSIONS)}", ""

        # Read the file directly from the path
        with open(file_path, 'rb') as f:
            from utils.resume_parser import parse_resume
            resume_text = parse_resume(f.read(), file_ext)

        global resume_text_state
        resume_text_state = resume_text

        return f"✅ Resume loaded successfully: {file_path.name}", resume_text

    except Exception as e:
        return f"❌ Error reading file: {str(e)}", ""


def analyze_with_ai(resume_text_input):
    if not resume_text_input or resume_text_input.strip() == "":
        return "❌ Please upload and load a resume first", "", "", "", "", ""

    try:
        global analysis_result_state
        analysis = analyze_resume_with_openai(resume_text_input)
        analysis_result_state = analysis

        return (
            format_overall_section(analysis),
            format_skills_section(analysis),
            format_experience_section(analysis),
            format_education_section(analysis),
            format_gaps_section(analysis),
            format_recommendations_section(analysis),
        )

    except Exception as e:
        return f"❌ Error during analysis: {str(e)}", "", "", "", "", ""


def format_overall_section(analysis):
    score = analysis.get("overall_score", {}).get("rating", 0)
    explanation = analysis.get("overall_score", {}).get("explanation", "")
    summary = analysis.get("summary", "")

    return f"""## 📊 Overall Assessment

**Score: {score}/100**

**Explanation:** {explanation}

### 📝 Executive Summary
{summary}
"""


def format_skills_section(analysis):
    skills = analysis.get("skills", {})
    output = "## 🔧 Skills Analysis\n\n### Technical Skills\n"

    technical = skills.get("technical", [])
    output += "\n".join([f"- {s}" for s in technical]) if technical else "- No technical skills identified\n"

    output += "\n\n### Soft Skills\n"
    soft = skills.get("soft", [])
    output += "\n".join([f"- {s}" for s in soft]) if soft else "- No soft skills identified\n"

    output += "\n\n### Skills to Develop\n"
    missing = skills.get("missing", [])
    output += "\n".join([f"- ❌ {s}" for s in missing]) if missing else "- No significant gaps identified\n"

    return output


def format_experience_section(analysis):
    experience = analysis.get("experience", {})
    output = "## 💼 Experience Review\n\n### Highlights\n"

    for h in experience.get("highlights", []):
        output += f"- ✅ {h}\n"

    output += "\n### Concerns\n"
    for c in experience.get("concerns", []):
        output += f"- ⚠️ {c}\n"

    return output


def format_education_section(analysis):
    education = analysis.get("education", {})
    return f"""## 🎓 Education Background

**Details:** {education.get('details', 'No education information provided')}

**Relevance:** {education.get('relevant', 'N/A')}
"""


def format_gaps_section(analysis):
    output = "## 🔍 Career Gaps & Concerns\n\n"

    gaps = analysis.get("career_gaps", [])
    output += "\n".join([f"- {g}" for g in gaps]) if gaps else "✅ No significant career gaps identified\n"

    job_compat = analysis.get("job_compatibility", {})
    output += "\n\n## 🎯 Job Market Compatibility\n\n### Strengths\n"

    for s in job_compat.get("strengths", []):
        output += f"- ✅ {s}\n"

    output += "\n### Areas to Improve\n"
    for w in job_compat.get("weaknesses", []):
        output += f"- ⚠️ {w}\n"

    return output


def format_recommendations_section(analysis):
    recs = analysis.get("recommendations", [])
    output = "## 💡 Improvement Recommendations\n\n"

    for i, r in enumerate(recs, 1):
        output += f"{i}. {r}\n"

    return output if recs else output + "No specific recommendations available\n"


def export_json(_):
    if analysis_result_state is None:
        return "No analysis available to export"

    return json.dumps(analysis_result_state, indent=2)


def export_text(_):
    if analysis_result_state is None:
        return "No analysis available to export"

    analysis = analysis_result_state
    report = "RESUME ANALYSIS REPORT\n" + "=" * 60 + "\n\n"
    report += f"OVERALL SCORE: {analysis.get('overall_score', {}).get('rating', 0)}/100\n"
    report += f"Rating: {analysis.get('overall_score', {}).get('explanation', '')}\n\n"
    report += analysis.get("summary", "")

    return report


def create_interface():
    with gr.Blocks(title="Resume Analyzer", theme=gr.themes.Soft()) as demo:

        gr.Markdown("""
        # 📄 Resume Analyzer
        ### AI-Powered Resume Analysis & Recommendations
        """)

        with gr.Tab("📤 Upload & Analyze"):
            file_upload = gr.File(label="Upload Resume", file_types=[".pdf", ".docx", ".doc", ".txt"], type="filepath")
            load_button = gr.Button("📖 Load Resume")
            status_output = gr.Textbox(label="Status", interactive=False)
            resume_preview = gr.Textbox(label="Resume Preview", lines=10, interactive=False)
            analyze_button = gr.Button("🤖 Analyze with AI", variant="primary")

            overall_output = gr.Markdown()
            skills_output = gr.Markdown()
            experience_output = gr.Markdown()
            education_output = gr.Markdown()
            gaps_output = gr.Markdown()
            recommendations_output = gr.Markdown()

            load_button.click(process_resume_file, file_upload, [status_output, resume_preview])
            analyze_button.click(
                analyze_with_ai,
                resume_preview,
                [overall_output, skills_output, experience_output, education_output, gaps_output, recommendations_output]
            )

        with gr.Tab("📥 Export Results"):
            json_btn = gr.Button("📋 Export as JSON")
            json_output = gr.Textbox(lines=15, interactive=False)

            text_btn = gr.Button("📄 Export as Text")
            text_output = gr.Textbox(lines=15, interactive=False)

            json_btn.click(export_json, inputs=[], outputs=json_output)
            text_btn.click(export_text, inputs=[], outputs=text_output)

    return demo


if __name__ == "__main__":
    demo = create_interface()
    demo.launch(
        server_name="0.0.0.0",
        server_port=7861,
        share=True
    )