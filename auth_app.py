"""AgriAgent email-authentication and farmer portal."""

import os
import io
import csv
import base64
import streamlit as st

from utils.authentication import (
    register_farmer,
    login_farmer,
    logout_farmer,
    send_password_reset_email,
    complete_password_reset,
    get_current_farmer,
    ensure_farmer_profile,
)
from utils.supabase_client import get_supabase_client
from utils.translations import tr, translate_location_value, translate_profile_value

from agents.user_entry import UserEntryAgent
from tools.speech_to_text import SpeechToText
from tools.image_analysis import CropImageAnalyzer
from agents.supervisor_agent import SupervisorAgent
from agents.dynamic_orchestrator import DynamicOrchestrator
from agents.agent_interface import build_agent_request
from integration.ui import fingerprint, render_consolidated_response

st.set_page_config(
    page_title="AgriAgent | Farmer Portal",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ---------- Styling ----------
st.markdown(
    """
    <style>
      :root { color-scheme: light; }
      .block-container {
        max-width: 1120px;
        padding: 1.5rem 1.15rem 2rem;

      }
      .hero {
        padding: 1.25rem 1.4rem;
        border-radius: 20px;
        background: linear-gradient(115deg, #e8f5e9 0%, #eff8f1 58%, #e8f1fb 100%);
        margin-bottom: 1.1rem;
        border: 1px solid #e0eee3;
      }
      .hero h1 { margin: 0; color: #174b35; font-size: 2rem; }
      .hero p { margin: .35rem 0 0; color: #52645b; }
      .muted { color: #52645b; }
      div.stButton > button, div.stFormSubmitButton > button {
        border-radius: 12px;
        min-height: 2.8rem;
        font-weight: 600;
      }
      [data-testid="stMetric"] {
        background: #f5faf6;
        padding: 12px;
        border: 1px solid #e5efe7;
        border-radius: 14px;
      }
      [data-testid="stFileUploader"] section {
        border-radius: 14px;
      }
      .section-card {
        background: #f7fbf7;
        border: 1px solid #e5efe7;
        border-radius: 16px;
        padding: 1rem;
      }
      @media (max-width: 768px) {
        .block-container {
          padding: .65rem .7rem 1.4rem;
        }
        .hero {
          padding: 1rem;
          border-radius: 15px;
          margin-bottom: .8rem;
        }
        .hero h1 { font-size: 1.65rem; }
        h1 { font-size: 1.65rem !important; }
        h2 { font-size: 1.35rem !important; }
        h3 { font-size: 1.15rem !important; }
        [data-testid="stHorizontalBlock"] {
          flex-wrap: wrap;
          gap: .55rem;
        }
        [data-testid="column"] {
          min-width: 100% !important;
          width: 100% !important;
          flex: 1 1 100% !important;
        }
        [data-testid="stTabs"] [role="tablist"] {
          gap: .2rem;
          overflow-x: auto;
        }
        [data-testid="stTabs"] button {
          padding: .45rem .55rem;
          font-size: .82rem;
        }
        div.stButton > button, div.stFormSubmitButton > button {
          width: 100%;
        }
        [data-testid="stMetric"] { padding: 9px; }
        iframe { max-width: 100% !important; }
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Agricultural background image ----------

BACKGROUND_IMAGE_PATH = os.path.join(
    os.path.dirname(__file__),
    "assets",
    "agriagent_background.jpg"
)

if os.path.exists(BACKGROUND_IMAGE_PATH):
    with open(BACKGROUND_IMAGE_PATH, "rb") as image_file:
        background_base64 = base64.b64encode(
            image_file.read()
        ).decode()

    st.markdown(
        f"""
        <style>
        .stApp {{
            background-image:
                linear-gradient(
                    rgba(255, 255, 255, 0.78),
                    rgba(255, 255, 255, 0.82)
                ),
                url("data:image/jpeg;base64,{background_base64}");

            background-size: cover;
            background-position: center;
            background-repeat: no-repeat;
            background-attachment: fixed;
        }}

        [data-testid="stHeader"] {{
            background: transparent;
        }}

        .hero {{
            background: rgba(235, 247, 237, 0.90);
            backdrop-filter: blur(8px);
        }}

        [data-testid="stMetric"] {{
            background: rgba(245, 250, 246, 0.92);
            backdrop-filter: blur(5px);
        }}

        .section-card {{
            background: rgba(247, 251, 247, 0.92);
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

LANGUAGES = ["Kannada", "English", "Hindi", "Other"]


def show_reset_password_flow():
    """Complete password recovery after Supabase redirects with a PKCE code."""
    st.subheader(tr("Create a new password"))
    st.write(tr("Your email reset link has been opened. Enter a new password below."))
    with st.form("complete_password_reset_form"):
        new_password = st.text_input(tr("New password"), type="password")
        confirm_password = st.text_input(tr("Confirm new password"), type="password")
        submitted = st.form_submit_button(tr("Update password"), use_container_width=True)

    if submitted:
        if len(new_password) < 8:
            st.error(tr("Use a password with at least 8 characters."))
        elif new_password != confirm_password:
            st.error(tr("The passwords do not match."))
        else:
            result = complete_password_reset(new_password)
            if result["status"] == "success":
                st.success(tr("Password updated. You can now log in with your new password."))
                st.session_state.pop("password_recovery_session", None)
                st.query_params.clear()
                st.rerun()
            else:
                st.error(result["message"])



def route_question_to_agents(pending, profile=None):
    """Route a farmer question immediately after it is submitted."""
    with st.spinner(tr("Checking your question and preparing a response...")):
        supervisor_result = SupervisorAgent().understand(
            pending.get("query", ""),
            input_type=pending.get("input_type", "text"),
        )

        request_payload = build_agent_request(
            farmer_profile=profile,
            query=pending.get("query", ""),
            input_type=pending.get("input_type", "text"),
            detected_language=pending.get("language", "unknown"),
            response_language=(profile or {}).get("preferred_language")
            or pending.get("language_name", "English"),
            attachments={
                "files": [],
                "extracted_text": "",
                "image_analysis": None,
            },
            selected_agents=supervisor_result.get("selected_agents", []),
        )

        orchestration_result = DynamicOrchestrator().coordinate(
            supervisor_result,
            request_payload=request_payload,
        )

    st.session_state["agriagent_routing_result"] = {
        "supervisor": supervisor_result,
        "request_payload": request_payload,
        "orchestrator": orchestration_result,
    }



def show_captured_question(profile=None):
    """Process a farmer's question and display a consolidated response."""

    pending = st.session_state.get("agriagent_pending_question")
    if not pending:
        return

    input_id = fingerprint([pending, profile])

    # Process only when the question or farmer profile changes.
    if st.session_state.get("agriagent_question_result_inputs") != input_id:

        st.session_state.pop("agriagent_routing_result", None)

        try:
            request_payload = build_agent_request(
                farmer_profile=profile,
                query=pending.get("query", ""),
                input_type=pending.get("input_type", "text"),
                detected_language=pending.get("detected_language", "English"),
                response_language=pending.get("response_language", "English"),
            )

            orchestrator_result = DynamicOrchestrator().coordinate(
                request_payload=request_payload,
                use_model=True,
            )

            st.session_state["agriagent_routing_result"] = {
                "request_payload": request_payload,
                "orchestrator": orchestrator_result
            }
            st.session_state["agriagent_question_result_inputs"] = input_id

        except Exception as exc:
            st.error(
                "We could not prepare your recommendation. "
                "Please try submitting your question again."
            )
            print("AgriAgent routing error:", exc)
            return

    routing = st.session_state.get("agriagent_routing_result")
    if not routing:
        return

    st.chat_message("user").write(pending.get("query", ""))

    with st.chat_message("assistant"):
        render_consolidated_response(
            routing["orchestrator"],
            "agriagent_question_download",
        )


def show_farmer_input_section(profile=None):
    """Accept typed or recorded questions and prepare them for agent routing."""
    st.divider()
    st.subheader(tr("💬 Ask AgriAgent"))
    st.write(tr("Type your agricultural question or record it using your microphone."))

    text_tab, voice_tab, image_tab, attachment_tab = st.tabs([
        tr("⌨️ Text question"), tr("🎙️ Voice question"), tr("🖼️ Crop image"), tr("📎 Attachments")
    ])

    with text_tab:
        with st.form("agriagent_text_question_form", clear_on_submit=False):
            typed_question = st.text_area(
                tr("Enter your question"),
                placeholder=tr("Example: Why are the leaves of my coconut tree turning yellow?"),
                height=120,
                key="agriagent_typed_question",
            )
            text_submit = st.form_submit_button(
                tr("Submit text question"), use_container_width=True
            )

        
        if text_submit:
            result = UserEntryAgent().detect_language(typed_question)

            if result.get("status") == "success":
                pending = {
                    "query": result["query"],
                    "input_type": "text",
                    "language": result.get("language", "unknown"),
                    "language_name": result.get("language_name", "Unknown"),
                    "language_source": result.get("language_source", "automatic"),
                }

                st.session_state["agriagent_pending_question"] = {
                    "query": pending["query"],
                    "input_type": "text",
                    "detected_language": pending.get("language_name", "English"),
                    "response_language": st.session_state.get(
                        "agriagent_selected_language", "English"
                    ),
                }

                st.session_state.pop("agriagent_question_result_inputs", None)

                st.success(
                    tr("Your question has been submitted. Preparing your recommendation...")
                )
            else:
                st.warning(
                    result.get("message", tr("Please enter a valid question."))
                )

    with voice_tab:
        st.caption(
            tr("Select the microphone recorder, allow browser microphone access, and record your question.")
        )
        audio_recording = st.audio_input(
            tr("Record your agricultural question"), key="agriagent_audio_recording"
        )

        if audio_recording is not None:
            if st.button(
                tr("Convert voice to text"), type="primary", key="agriagent_transcribe_button"
            ):
                try:
                    with st.spinner(tr("Converting your voice into text using Whisper...")):
                        speech_result = SpeechToText().transcribe_audio(audio_recording)

                    if speech_result.get("status") == "success":
                        st.session_state["agriagent_voice_transcript"] = speech_result.get(
                            "transcribed_text", ""
                        )
                        st.session_state["agriagent_voice_language"] = speech_result.get(
                            "language_name", "Unknown"
                        )
                        st.session_state["agriagent_voice_language_code"] = speech_result.get(
                            "detected_language", "unknown"
                        )
                        st.session_state["agriagent_voice_supported"] = speech_result.get(
                            "language_supported", False
                        )
                    else:
                        st.error(speech_result.get("message", tr("Voice transcription failed.")))
                except Exception as exc:
                    st.error(
                        "Voice processing could not start. Check that GROQ_API_KEY is "
                        f"available in your .env file. Details: {exc}"
                    )

        if "agriagent_voice_transcript" in st.session_state:
            st.text_area(
                tr("Recognized text (you can edit it before submitting)"),
                key="agriagent_voice_transcript",
                height=120,
            )
            detected_language = st.session_state.get("agriagent_voice_language", "Unknown")
            st.caption(f"{tr('Whisper detected language:')} {detected_language}")

            if st.button(
                tr("Submit voice question"), type="primary", key="agriagent_submit_voice_question"
            ):
                final_transcript = st.session_state.get("agriagent_voice_transcript", "").strip()
                if not final_transcript:
                    st.warning(tr("The recognized text is empty. Please record your question again."))
                else:
                    pending = {
                        "query": final_transcript,
                        "input_type": "voice",
                        "language": st.session_state.get("agriagent_voice_language_code", "unknown"),
                        "language_name": detected_language,
                        "language_source": "Whisper automatic detection",
                    }
                    st.session_state["agriagent_pending_question"] = {
                        "query": final_transcript,
                        "input_type": "voice",
                         "detected_language": detected_language,
                        "response_language": st.session_state.get(
                            "agriagent_selected_language", "English"
                        ),
                    }

                    st.session_state.pop("agriagent_question_result_inputs", None)

                    st.success(tr("Your voice question has been submitted. Preparing your recommendation..."))


    with image_tab:
        st.caption(
            tr("You can upload an existing crop photo or take a new photo using your device camera. A clear close-up of the affected leaf, stem or fruit is helpful.")
        )

        image_source = st.radio(
            tr("Choose how you want to provide the crop image"),
            ["Upload Image", "Take Photo"],
            horizontal=True,
            key="agriagent_image_source",
            format_func=tr,
        )

        selected_crop_image = None

        if image_source == tr("Upload Image"):
            selected_crop_image = st.file_uploader(
                tr("Choose a crop image"),
                type=["jpg", "jpeg", "png"],
                key="agriagent_crop_image_upload",
            )
        else:
            selected_crop_image = st.camera_input(
                tr("Take a photo of your crop"),
                key="agriagent_crop_camera",
            )

        if selected_crop_image is not None:
            image_name = getattr(selected_crop_image, "name", None) or (
                "camera_capture.jpg"
                if image_source == tr("Take Photo")
                else "uploaded_crop_image"
            )

            st.image(
                selected_crop_image,
                caption=tr("Crop image selected for analysis"),
                use_container_width=True,
            )

            image_question = st.text_area(
                tr("What problem have you noticed? (optional)"),
                placeholder=tr("Example: The leaves have brown spots and are drying."),
                key="agriagent_image_question",
                height=90,
            )

            if st.button(
                tr("Analyze crop image"),
                type="primary",
                key="agriagent_analyze_image_button",
            ):
                response_language = (
                    (profile or {}).get("agriagent_selected_language") or "English"
                )

                with st.spinner(tr("Examining the crop image...")):
                    image_result = CropImageAnalyzer().analyze_image(
                        selected_crop_image,
                        farmer_question=image_question,
                        response_language=response_language,
                    )

                if image_result.get("status") == "success":
                    st.session_state["agriagent_pending_image_case"] = {
                        "input_type": "image",
                        "farmer_question": image_question.strip(),
                        "analysis": image_result["analysis"],
                        "response_language": response_language,
                        "model": image_result.get("model"),
                        "image_name": image_name,
                    }

                    st.session_state.pop(
                        "agriagent_image_result_inputs", None
                    )

                    st.success(tr("Image analysis completed."))

                else:
                    st.error(
                        "Image analysis could not be completed: "
                        + image_result.get("message", "Unknown error")
                    )

        else:
            if image_source == tr("Take Photo"):
                st.info(
                    tr("Allow camera access in your browser, then take a photo to continue.")
                )
            else:
                st.info(tr("Choose an image file to continue."))

        saved_image_case = st.session_state.get(
            "agriagent_pending_image_case"
        )

        if saved_image_case:
            st.markdown(tr("#### Crop image analysis"))
            st.markdown(saved_image_case.get("analysis", ""))

            st.caption(
                "Preliminary AI image assessment only. It is not a confirmed diagnosis."
            )

            image_input_id = fingerprint([saved_image_case, profile])

            if st.session_state.get(
                "agriagent_image_result_inputs"
            ) != image_input_id:

                try:
                    image_query = (
                        saved_image_case.get("farmer_question")
                        or "Please review the visible crop symptoms in this image."
                    )

                    response_language = saved_image_case.get(
                        "response_language", "English"
                    )

                    with st.spinner(
                        tr("Preparing your crop recommendation...")
                    ):
                        supervisor_result = SupervisorAgent().understand(
                            image_query,
                            input_type="image",
                            image_analysis=saved_image_case.get("analysis"),
                        )

                        request_payload = build_agent_request(
                            farmer_profile=profile,
                            query=image_query,
                            input_type="image",
                            detected_language="unknown",
                            response_language=response_language,
                            attachments={
                                "files": [
                                    saved_image_case.get(
                                        "image_name", "crop_image"
                                    )
                                ],
                                "extracted_text": "",
                                "image_analysis": saved_image_case.get(
                                    "analysis"
                                ),
                            },
                            selected_agents=supervisor_result.get(
                                "selected_agents", []
                            ),
                        )

                        orchestration_result = DynamicOrchestrator().coordinate(
                            supervisor_result,
                            request_payload=request_payload,
                            use_model=True,
                        )

                    st.session_state["agriagent_image_routing_result"] = {
                        "supervisor": supervisor_result,
                        "request_payload": request_payload,
                        "orchestrator": orchestration_result,
                    }

                    st.session_state[
                        "agriagent_image_result_inputs"
                    ] = image_input_id

                except Exception as exc:
                    st.error(
                        "We could not prepare your crop recommendation. "
                        "Please try again."
                    )
                    print("AgriAgent image routing error:", exc)

            image_routing = st.session_state.get(
                "agriagent_image_routing_result"
            )

            if (
                image_routing
                and st.session_state.get(
                    "agriagent_image_result_inputs"
                ) == image_input_id
            ):
                with st.chat_message("assistant"):
                    render_consolidated_response(
                        image_routing["orchestrator"],
                        "agriagent_image_download",
                    )


    with attachment_tab:
        st.write(tr("Attach supporting files for your agricultural question."))
        st.caption(
            "Allowed formats only: JPG, JPEG, PNG, PDF, CSV and TXT. "
            "Other file formats are not accepted."
        )
        attached_files = st.file_uploader(
            "Choose attachment(s)",
            type=["jpg", "jpeg", "png", "pdf", "csv", "txt"],
            accept_multiple_files=True,
            key="agriagent_supporting_attachments",
        )

        attachment_question = st.text_area(
            "Add a question about these attachments (optional)",
            placeholder="Example: Please review my soil test report and suggest what I should check.",
            key="agriagent_attachment_question",
            height=90,
        )

        if attached_files and st.button(
            tr("Process attachments"), type="primary", key="agriagent_process_attachments"
        ):
            allowed_extensions = {"jpg", "jpeg", "png", "pdf", "csv", "txt"}
            extracted_parts = []
            image_assessments = []
            processed_names = []
            errors = []
            response_language = (profile or {}).get("preferred_language") or "English"

            with st.spinner(tr("Reading and processing your attachments...")):
                for uploaded_file in attached_files:
                    filename = uploaded_file.name
                    extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

                    # Validate again in Python; uploader filtering alone is not a security check.
                    if extension not in allowed_extensions:
                        errors.append(f"{filename}: unsupported file format.")
                        continue

                    file_bytes = uploaded_file.getvalue()
                    try:
                        if extension in {"jpg", "jpeg", "png"}:
                            image_result = CropImageAnalyzer().analyze_image(
                                io.BytesIO(file_bytes),
                                farmer_question=attachment_question,
                                response_language=response_language,
                            )
                            if image_result.get("status") == "success":
                                assessment = image_result.get("analysis", "")
                                image_assessments.append(
                                    f"Image file: {filename}\n{assessment}"
                                )
                                extracted_parts.append(
                                    f"Crop image assessment for {filename}:\n{assessment}"
                                )
                                st.image(file_bytes, caption=filename, use_container_width=True)
                            else:
                                errors.append(
                                    f"{filename}: image analysis failed - "
                                    + image_result.get("message", "Unknown error")
                                )

                        elif extension == "pdf":
                            try:
                                from pypdf import PdfReader
                            except ImportError:
                                errors.append(
                                    f"{filename}: PDF support needs the pypdf package. "
                                    "Install it using: pip install pypdf"
                                )
                                continue

                            reader = PdfReader(io.BytesIO(file_bytes))
                            pdf_text = "\n".join(
                                page.extract_text() or "" for page in reader.pages
                            ).strip()
                            if pdf_text:
                                extracted_parts.append(
                                    f"PDF document: {filename}\n{pdf_text}"
                                )
                                st.success(f"{tr('Read PDF: ')}{filename}")
                                with st.expander(f"View extracted text — {filename}"):
                                    st.text(pdf_text[:12000])
                            else:
                                errors.append(
                                    f"{filename}: no selectable text was found. "
                                    "Scanned PDFs need OCR support, which is not added yet."
                                )

                        elif extension == "csv":
                            csv_text = file_bytes.decode("utf-8-sig")
                            rows = list(csv.reader(io.StringIO(csv_text)))
                            if rows:
                                extracted_parts.append(
                                    f"CSV data: {filename}\n{csv_text}"
                                )
                                st.success(f"{tr('Read CSV: ')}{filename}")
                                st.dataframe(rows[:21], use_container_width=True)
                            else:
                                errors.append(f"{filename}: the CSV file is empty.")

                        elif extension == "txt":
                            try:
                                text_content = file_bytes.decode("utf-8-sig")
                            except UnicodeDecodeError:
                                text_content = file_bytes.decode("utf-8", errors="replace")
                            if text_content.strip():
                                extracted_parts.append(
                                    f"Text document: {filename}\n{text_content}"
                                )
                                st.success(f"{tr('Read text file: ')}{filename}")
                                with st.expander(f"View text — {filename}"):
                                    st.text(text_content[:12000])
                            else:
                                errors.append(f"{filename}: the text file is empty.")

                        processed_names.append(filename)

                    except Exception as exc:
                        errors.append(f"{filename}: could not be processed ({exc}).")

            if extracted_parts:
                combined_attachment_text = "\n\n".join(extracted_parts)
                st.session_state["agriagent_pending_attachments"] = {
                    "question": attachment_question.strip(),
                    "content": combined_attachment_text,
                    "image_analysis": "\n\n".join(image_assessments),
                    "files": processed_names,
                    "response_language": response_language,
                }
                st.success(
                    f"Processed {len(processed_names)} attachment(s). "
                    "Their readable content is ready for agent routing."
                )

            for error in errors:
                st.warning(error)

        
        saved_attachments = st.session_state.get(
            "agriagent_pending_attachments"
        )

        if saved_attachments:
            st.markdown(tr("#### Processed attachment summary"))

            st.write(
                tr("**Files:** ")
                + ", ".join(saved_attachments.get("files", []))
            )

            st.caption(
                "Extracted document text and preliminary image assessments "
                "are available for preparing your recommendation."
            )

            attachment_input_id = fingerprint(
                [saved_attachments, profile]
            )

            if st.session_state.get(
                "agriagent_attachment_result_inputs"
            ) != attachment_input_id:

                try:
                    combined_query = (
                        saved_attachments.get("question")
                        or "Please review the attached agricultural files "
                           "and provide relevant guidance."
                    )

                    image_analysis_text = (
                        saved_attachments.get("image_analysis") or None
                    )

                    response_language = saved_attachments.get(
                        "response_language", "English"
                    )

                    route_input_type = (
                        "image" if image_analysis_text else "text"
                    )

                    with st.spinner(
                        tr("Preparing your attachment-based recommendation...")
                    ):
                        supervisor_result = SupervisorAgent().understand(
                            combined_query,
                            input_type=route_input_type,
                            image_analysis=image_analysis_text,
                        )

                        request_payload = build_agent_request(
                            farmer_profile=profile,
                            query=combined_query,
                            input_type=route_input_type,
                            detected_language="unknown",
                            response_language=response_language,
                            attachments={
                                "files": saved_attachments.get("files", []),
                                "extracted_text": saved_attachments.get(
                                    "content", ""
                                ),
                                "image_analysis": image_analysis_text or "",
                            },
                            selected_agents=supervisor_result.get(
                                "selected_agents", []
                            ),
                        )

                        orchestration_result = (
                            DynamicOrchestrator().coordinate(
                                supervisor_result,
                                request_payload=request_payload,
                                use_model=True,
                            )
                        )

                    st.session_state[
                        "agriagent_attachment_routing_result"
                    ] = {
                        "supervisor": supervisor_result,
                        "request_payload": request_payload,
                        "orchestrator": orchestration_result,
                    }

                    st.session_state[
                        "agriagent_attachment_result_inputs"
                    ] = attachment_input_id

                except Exception as exc:
                    st.error(
                        "We could not prepare your attachment-based "
                        "recommendation. Please try again."
                    )
                    print("AgriAgent attachment routing error:", exc)

            attachment_routing = st.session_state.get(
                "agriagent_attachment_routing_result"
            )

            if (
                attachment_routing
                and st.session_state.get(
                    "agriagent_attachment_result_inputs"
                ) == attachment_input_id
            ):
                with st.chat_message("assistant"):
                    render_consolidated_response(
                        attachment_routing["orchestrator"],
                        "agriagent_attachment_download",
                    )

    show_captured_question(profile)

def show_logged_in_portal(user):
    """Mobile-friendly farmer dashboard while preserving existing workflows."""
    if st.session_state.get("active_page") == "profile":
        from profile_app import render_profile_page
        render_profile_page(user)
        return

    try:
        profile = ensure_farmer_profile(user)
    except Exception as exc:
        st.error(f"{tr('Your account is signed in, but the farmer profile could not be loaded')}: {exc}")
        profile = {}

    name = (profile or {}).get("full_name") or (getattr(user, "user_metadata", {}) or {}).get("full_name") or "Farmer"
    email = getattr(user, "email", "") or (profile or {}).get("email", "")
    preferred_language = (
        st.session_state.get("agriagent_selected_language")
        or (profile or {}).get("preferred_language")
        or "English"
    )   
    st.session_state["agriagent_selected_language"] = preferred_language

    st.markdown(
        f"""
        <div class="hero">
          <h1>🌱 AgriAgent</h1>
          <p>{tr('Your farming assistant for crop, weather and farm-related questions')}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    top_left, top_right = st.columns([4, 1])
    with top_left:
        st.subheader(f"{tr('Namaskara,')} {name} 👋")
        st.caption(f"{email} · {tr('Preferred language:')} {tr(preferred_language)}")
    with top_right:
        if st.button(tr("Log out"), use_container_width=True):
            result = logout_farmer()
            if result["status"] == "success":
                st.rerun()
            st.error(result["message"])

    st.markdown(tr("### Your farm at a glance"))
    c1, c2, c3 = st.columns(3)

    c1.metric(
        tr("State"),
        translate_profile_value(
            profile.get("state"),
            preferred_language,
            "state"
        ) if profile.get("state") else tr("Not set"),
    )

    c2.metric(
        tr("District"),
        translate_profile_value(
            profile.get("district"),
            preferred_language,
            "district"
        ) if profile.get("district") else tr("Not set"),
    )

    c3.metric(
        tr("Main crop"),
        translate_profile_value(
            profile.get("main_crop"),
            preferred_language,
            "main_crop"
        ) if profile.get("main_crop") else tr("Not set"),
    )

    if not profile.get("main_crop") or not profile.get("village"):
        st.info(tr("Add your farm details once so AgriAgent can use them when preparing advice."))
    else:
        st.caption(tr("Your saved farm details will be reused when you ask AgriAgent questions."))

    profile_label = tr("✏️ Complete farmer profile") if not profile.get("main_crop") else tr("✏️ Edit farmer profile")
    if st.button(profile_label, use_container_width=True, key="agriagent_open_profile"):
        st.session_state["active_page"] = "profile"
        st.rerun()

    with st.expander(tr("View saved farm details", preferred_language)):
        fields = [
        (tr("Full name", preferred_language), "full_name"),
        (tr("Email", preferred_language), "email"),
        (tr("Preferred language", preferred_language), "preferred_language"),
        (tr("State", preferred_language), "state"),
        (tr("District", preferred_language), "district"),
        (tr("Taluk", preferred_language), "taluk"),
        (tr("Village", preferred_language), "village"),
        (tr("Latitude", preferred_language), "farm_latitude"),
        (tr("Longitude", preferred_language), "farm_longitude"),
        (tr("Land area", preferred_language), "land_area"),
        (tr("Land area unit", preferred_language), "land_area_unit"),
        (tr("Main crop", preferred_language), "main_crop"),
        (tr("Soil type", preferred_language), "soil_type"),
        (tr("Irrigation method", preferred_language), "irrigation_method"),
    ]
    for label, key in fields:
        value = profile.get(key)
        if value:
            value = translate_profile_value(value, preferred_language, key)
        st.write(f"**{label}:** {value or tr('Not provided', preferred_language)}")
        
    show_farmer_input_section(profile)

# ---------- Capture Supabase recovery URL fragment ----------
if not st.session_state.get("password_recovery_session"):
    st.components.v1.html(
        """
        <script>
        const parentWindow = window.parent;
        const hash = parentWindow.location.hash;

        if (
            hash &&
            hash.includes("access_token=") &&
            hash.includes("refresh_token=") &&
            hash.includes("type=recovery")
        ) {
            const params = new URLSearchParams(hash.substring(1));
            const url = new URL(parentWindow.location.href);

            ["access_token", "refresh_token", "expires_at",
             "expires_in", "token_type", "type"].forEach(key => {
                if (params.has(key)) {
                    url.searchParams.set(key, params.get(key));
                }
            });

            url.hash = "";

            parentWindow.history.replaceState({}, "", url.toString());
            parentWindow.location.reload();
        }
        </script>
        """,
        height=0,
    )

# ---------- Handle Supabase password-recovery callback ----------
try:
    callback_code = st.query_params.get("code")
    token_hash = st.query_params.get("token_hash")
    recovery_type = st.query_params.get("type")
    access_token = st.query_params.get("access_token")
    refresh_token = st.query_params.get("refresh_token")
    recovery_mode = st.query_params.get("mode") == "reset"

    has_implicit_tokens = (
        access_token and refresh_token and recovery_type == "recovery"
    )

    if (
        (callback_code and recovery_mode)
        or (token_hash and recovery_type == "recovery")
        or has_implicit_tokens
    ) and not st.session_state.get("password_recovery_session"):

        callback_result = complete_password_reset(
            exchange_only=True,
            auth_code=callback_code,
            token_hash=token_hash,
            recovery_type=recovery_type,
            access_token=access_token,
            refresh_token=refresh_token,
        )

        if callback_result["status"] == "success":
            st.session_state["password_recovery_session"] = True

            # Remove temporary authentication tokens from the URL.
            st.query_params.clear()

        else:
            st.error(callback_result["message"])

except Exception as exc:
    st.error(
        f"{tr('Could not process the password-reset link')}: {exc}"
    )

if st.session_state.get("password_recovery_session"):
    show_reset_password_flow()
    st.stop()


# ---------- First-time language selection ----------
# Show this minimal screen only until the visitor chooses and applies a language.
if not st.session_state.get("agriagent_language_selected", False):
    st.markdown(
        """
        <div style="text-align:center; padding: 2.5rem 0 1.2rem;">
          <h1 style="color:#174b35; margin-bottom:0;">🌱 AgriAgent</h1>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if "agriagent_entry_language" not in st.session_state:
        st.session_state["agriagent_entry_language"] = "English"

    st.selectbox(
        tr("Choose your language"),
        LANGUAGES,
        key="agriagent_entry_language",
        format_func=tr,
        label_visibility="visible",
        help=tr("This preference will be saved with your farmer account when you register."),
    )

    if st.button(tr("Continue"), type="primary", use_container_width=True, key="agriagent_language_continue"):
        st.session_state["agriagent_selected_language"] = st.session_state["agriagent_entry_language"]
        st.session_state["agriagent_language_selected"] = True
        st.rerun()

    st.stop()

entry_language = st.session_state.get("agriagent_selected_language", "English")

# ---------- Open farmer dashboard if logged in ----------

if st.session_state.get("supabase_user"):
    user = st.session_state["supabase_user"]
    show_logged_in_portal(user)
    st.stop()

# ---------- Login and registration ----------

st.markdown("## 🌱 Welcome to AgriAgent")

auth_option = st.radio(
    "Choose an option",
    ["Login", "Create Account", "Forgot Password"],
    horizontal=True,
    key="agriagent_auth_option",
)

if auth_option == "Login":

    st.subheader(tr("Login to AgriAgent"))

    with st.form("email_login_form"):
        email = st.text_input(
            tr("Email address"),
            placeholder="name@example.com"
        )
        password = st.text_input(
            tr("Password"),
            type="password"
        )
        login_clicked = st.form_submit_button(
            tr("Login"),
            use_container_width=True
        )

    if login_clicked:
        if not email.strip() or not password:
            st.warning(tr("Enter your email address and password."))
        else:
            with st.spinner(tr("Signing in...")):
                result = login_farmer(email, password)

            if result["status"] == "success":
                st.success(tr("Login successful."))
                st.rerun()
            else:
                st.error(result["message"])


elif auth_option == "Create Account":

    st.subheader(tr("Create your AgriAgent account"))
    st.caption(tr("Use your email address and password. Phone login is not used."))

    with st.form("email_registration_form"):
        full_name = st.text_input(tr("Full name"))
        reg_email = st.text_input(
            tr("Email address"),
            placeholder="name@example.com"
        )
        reg_password = st.text_input(
            tr("Create password"),
            type="password"
        )
        confirm_password = st.text_input(
            tr("Confirm password"),
            type="password"
        )

        preferred_language = st.session_state.get(
            "agriagent_selected_language",
            entry_language
        )

        register_clicked = st.form_submit_button(
            tr("Create account"),
            use_container_width=True
        )

    if register_clicked:
        if not full_name.strip() or not reg_email.strip() or not reg_password:
            st.warning(tr("Complete your name, email address and password."))

        elif len(reg_password) < 8:
            st.error(tr("Use a password with at least 8 characters."))

        elif reg_password != confirm_password:
            st.error(tr("The passwords do not match."))

        else:
            with st.spinner(tr("Creating your account...")):
                result = register_farmer(
                    full_name=full_name,
                    email=reg_email,
                    password=reg_password,
                    profile_data={
                        "preferred_language": preferred_language
                    },
                )

            if result["status"] == "success":
                st.success(result["message"])

                if result.get("needs_email_confirmation"):
                    st.info(
                        tr("Check your inbox and confirm your email address, "
                           "then return here to log in.")
                    )
                else:
                    st.rerun()
            else:
                st.error(result["message"])


elif auth_option == "Forgot Password":

    st.subheader(tr("Reset your password"))

    st.write(
        tr("Enter your registered email address. "
           "We will send you a secure reset link.")
    )

    with st.form("send_password_reset_form"):
        reset_email = st.text_input(
            tr("Registered email address"),
            placeholder="name@example.com"
        )

        reset_clicked = st.form_submit_button(
            tr("Send reset link"),
            use_container_width=True
        )

    if reset_clicked:
        if not reset_email.strip():
            st.warning(tr("Enter your registered email address."))

        else:
            app_url = os.getenv("APP_URL", "http://localhost:8501")
            redirect_url = app_url.rstrip("/") + "/?mode=reset"

            with st.spinner(tr("Requesting password reset...")):
                result = send_password_reset_email(
                    reset_email,
                    redirect_url
                )

            if result["status"] == "success":
                st.success(
                    tr("If the address is registered, a password-reset "
                       "email will be sent. Check your inbox and spam folder.")
                )
            else:
                st.error(result["message"])

st.divider()
st.caption(tr("AgriAgent | Email-based authentication | Agricultural Decision Support System"))
