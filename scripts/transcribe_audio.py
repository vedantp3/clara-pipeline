"""Transcribe audio using Gemini 2.5 Flash and save as onboarding transcript."""
import google.generativeai as genai
import os, sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    print("ERROR: GEMINI_API_KEY not set")
    sys.exit(1)

genai.configure(api_key=api_key)

audio_path = r"D:\Placement\Companies\clara ai\audio1975518882.m4a"
output_path = r"D:\Placement\Companies\clara ai\clara-pipeline\inputs\onboarding\account_001_onboarding.txt"

print(f"Uploading audio ({os.path.getsize(audio_path) / 1e6:.1f} MB)...")
audio_file = genai.upload_file(audio_path, mime_type="audio/mp4")
print(f"Upload complete. Transcribing...")

model = genai.GenerativeModel("gemini-2.5-flash")

prompt = """Transcribe this audio recording into a full, detailed conversation transcript.

CRITICAL FORMATTING RULES:
1. Each time a DIFFERENT person speaks, start a NEW LINE with their name followed by a colon
2. NEVER combine multiple speakers into one paragraph or one line
3. Even short responses like "Yeah" or "Okay" must be on their own separate line
4. Format: "Speaker Name: their words here" — then a line break before the next speaker

CONTENT RULES:
5. Identify speakers by their real names as mentioned in the conversation (e.g., Bharat, Ben, Pawan)
6. Include EVERY word spoken — do not summarize, skip, or paraphrase anything
7. Preserve filler words (um, uh, like), interruptions, and natural speech patterns
8. This is an onboarding call for an AI voice agent service called Clara — capture ALL business details precisely (phone numbers, email addresses, company names, fees, hours, etc.)

HEADER:
9. Start with: [Onboarding Call Transcript — Ben's Electric Solutions]
10. Add: Date: January 9, 2026
11. Add: Participants: list all speakers identified

OUTPUT EXAMPLE FORMAT:
Bharat: Hello, how are you?
Ben: I'm doing well, thanks.
Pawan: Great to meet you, Ben.
Ben: You too.

IMPORTANT: Do NOT put multiple speaker turns in a single line or paragraph. Every speaker change = new line."""

response = model.generate_content([prompt, audio_file])
transcript = response.text

with open(output_path, "w", encoding="utf-8") as f:
    f.write(transcript)

print(f"Saved: {output_path}")
print(f"Length: {len(transcript)} chars, {len(transcript.splitlines())} lines")
