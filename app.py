from pathlib import Path
src=Path('app.py')
s=src.read_text(encoding='utf-8')
def sub(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
def cut(a,b,new):
    global s
    i=s.index(a); j=s.index(b); s=s[:i]+new+s[j:]

# calm ChatGPT-style look
cut("drops = \"\".join(",'st.markdown("""<style>','')
sub("""</style>\"\"\" + f'<div class="drops">{drops}</div>', unsafe_allow_html=True)""",
"""
/* Calm ChatGPT-style layout */
.stApp, [data-testid="stBottom"] > div { background: #212121 !important; }
[data-testid="stSidebar"] { background: #171717; border-right: 0; }
.block-container { max-width: 768px; }
[data-testid="stSidebar"] .stButton button { min-height: 2.2rem; }
[data-testid="stSidebar"] .stButton button p { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.brand { margin-bottom: .6rem; }
.hero { margin-top: 18vh; }
.hero img { width: 64px; animation: none; box-shadow: none; }
.hero-title { font-size: 1.75rem; font-weight: 600; }
.st-key-starters button { background: transparent; border-color: #3a3a3a; min-height: 3.4rem; }
.st-key-starters button:hover { background: #2f2f2f; transform: none; }
[data-testid="stChatMessage"]:has([data-testid="chatAvatarIcon-user"]) {
  background: #303030 !important; border: 0 !important;
  width: fit-content; max-width: 80%; margin-left: auto; }
[data-testid="stChatMessage"] [data-testid="chatAvatarIcon-user"] { display: none; }
[data-testid="stChatInput"] > div { background: #303030 !important; border-color: #424242 !important; box-shadow: none; }
</style>\""", unsafe_allow_html=True)""")

# streaming + safe retry
sub("def ask(prompt, files):","def ask(prompt, files, old=None):")
sub("""        st.warning("You've used today's credits.""","""        if old:
            D["threads"][S.tid]["messages"].extend(old)
        st.warning("You've used today's credits.""")
cut('    try:\n        with st.spinner','    msgs.append({"role": "model"',
'''    sources, widget, chunks = {}, "", []

    def stream():
        nonlocal widget
        for chunk in client().models.generate_content_stream(
                model=model_name, contents=history,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    tools=[types.Tool(google_search=types.GoogleSearch())])):
            meta = chunk.candidates[0].grounding_metadata if chunk.candidates else None
            if meta:
                for c in meta.grounding_chunks or []:
                    if c.web:
                        sources[c.web.uri] = c.web.title or "Source"
                if meta.search_entry_point:
                    widget = meta.search_entry_point.rendered_content or widget
            if chunk.text:
                chunks.append(chunk.text)
                yield chunk.text

    try:
        with st.chat_message("assistant", avatar=icon):
            st.write_stream(stream())
        if not chunks:
            raise ValueError("Gemini returned an empty reply. Try rephrasing.")
    except Exception as e:
        msgs.pop()
        if old:
            msgs.extend(old)
        else:
            S.files.pop((S.tid, len(msgs)), None)
        st.error(f"Couldn't get a reply, so no credit was used. {e}")
        return
''')
sub('"text": res.text,','"text": "".join(chunks),')

# helpers
sub("# ---------- Sidebar ----------",'''def regenerate():
    msgs = D["threads"][S.tid]["messages"]
    old = msgs[-2:]
    del msgs[-2:]
    S.pending = (old[0]["text"], S.files.get((S.tid, len(msgs)), []), old)

def delete_chat():
    D["threads"].pop(S.tid, None)
    S.tid = None
    save()

# ---------- Sidebar ----------''')

# attachments move into the message bar
cut('    with st.expander("Attach and record"','    with st.expander("Custom memory"',
'''    with st.expander("Voice note", icon=":material/mic:"):
        voice = st.audio_input("Record", key=f"voice{S.voice}")
        if voice and st.button("Send voice note", icon=":material/send:", width="stretch"):
            S.pending = ("Listen to my voice note and respond to it.", [read(voice)])
            S.page, S.voice = "chat", S.voice + 1

''')
sub('    st.divider()\n    if limit is None:','''    if S.tid in D["threads"]:
        st.button("Delete this chat", icon=":material/delete:", on_click=delete_chat, width="stretch")

    st.divider()
    if limit is None:''')

# regenerate + input
sub("    if S.pending:\n        p_text",'''    if msgs and msgs[-1]["role"] == "model" and not S.pending:
        st.button("Regenerate", icon=":material/refresh:", on_click=regenerate, type="tertiary")

    entry = st.chat_input("Message Zuko...", accept_file="multiple", file_type=FILE_TYPES)

    if S.pending:
        p_text''')
sub("p_text, p_files = S.pending","p_text, p_files, *old = S.pending")
sub("ask(p_text, p_files)","ask(p_text, p_files, *old)")
i=s.index('    if prompt := st.chat_input')
s=s[:i]+'''    elif entry:
        ask(entry.text or "Look at the attached file.", [read(f) for f in entry.files])
'''

# stop free self-upgrades
sub('st.secrets.get("allow_demo_plans", True)','st.secrets.get("allow_demo_plans", False)')
compile(s,'app.py','exec')
Path('app_backup.py').write_text(src.read_text(encoding='utf-8'),encoding='utf-8')
src.write_text(s,encoding='utf-8')
print('Done. The old version is in app_backup.py')
