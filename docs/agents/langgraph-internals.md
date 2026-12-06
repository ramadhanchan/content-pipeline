# Internals LangGraph & DeepAgents

Perilaku pustaka yang tidak terbaca dari signature dan mahal ditemukan ulang lewat membaca `site-packages`. Versi yang diuji: `deepagents 0.7.43`, `langgraph 1.2.24`, `langchain 1.5.2`, `langchain-core 1.8.5`, `langchain-deepseek 1.2.1`. Jika versi berubah, verifikasi ulang sebelum percaya.

## Checkpointer diwarisi pemanggilan agent di dalam node

`agent.invoke(...)` tanpa config eksplisit mengambil `RunnableConfig` aktif dari konteks node (`ensure_config`). Config itu membawa `configurable.thread_id` dan checkpointer graph luar. Saat node di-retry, agent lalu memutar ulang checkpoint lama, bukan memanggil model lagi.

Aturan proyek: setiap pemanggilan agent di dalam node memberi Thread id baru. Aturan ini ditegakkan di satu tempat, `agents.ask_agent`, yang dipakai `nodes/research.py` dan `nodes/qa.py`.

```python
ask_agent(agent, prompt)  # agents.py: thread_id = uuid4().hex
```

`publish` sengaja tidak lewat helper ini: node publish memakai config Thread utama karena butuh HITL. Test penjaga: `tests/test_qa.py::test_resume_after_a_qa_failure_retries_the_node`.

## HITL publish

`HumanInTheLoopMiddleware` mode default memancarkan `HITLRequest`:

```python
{"action_requests": [...], "review_configs": [...]}
```

Jawab dengan `Command(resume=HITLResponse)`:

```python
{"decisions": [{"type": "approve"}]}
{"decisions": [{"type": "reject", "message": "..."}]}
{"decisions": [{"type": "edit", "edited_action": {"name": "...", "args": {...}}}]}
```

Mode `per_call` memakai `ToolApprovalRequest` per tool call; repo ini memakai mode default. Sumber: `langchain/agents/middleware/human_in_the_loop.py` (`HITLRequest`, `HITLResponse`, `InterruptOnConfig`). Pembangun payload: `src/content_pipeline/gates.py::parse_publish_decision`.

**Penanda penolakan dan edit.** Keputusan `reject` menghasilkan `ToolMessage` dengan `status="error"` dan `add_notification_metadata(..., source="hitl_interrupt_decision", data={"decision": "reject"})`; metadata tersimpan di `additional_kwargs["lc_source"]`/`["lc_data"]` dan dibaca lewat `langchain_core.messages.get_notification_metadata`. Keputusan `edit` menambahkan notice di depan konten hasil tool. Karena itu `publish.py::read_publish_outcome` mendeteksi penolakan dari metadata (bukan teks) dan membaca path hasil dengan `rfind` pada prefix. Sumber: `langchain_core/messages/notification.py`, `human_in_the_loop.py::_answer_message`.

## interrupt() dan Command

`interrupt(value)` pertama kali melempar `GraphInterrupt`; value muncul di `__interrupt__`. `Command(resume=x)` membuat pemanggilan `interrupt` berikutnya mengembalikan `x`. Butuh checkpointer. Sumber: `langgraph/types.py` (`interrupt`, `Command`). Pemakaian: `src/content_pipeline/nodes/gate.py::gate_outline`, `src/content_pipeline/gates.py::resume_payload`, `src/content_pipeline/threads.py::read_thread`.

## Thinking mode DeepSeek

`init_chat_model(settings.model, extra_body={"thinking": {"type": "disabled"}})`. `extra_body` berasal dari base OpenAI-compatible dan diteruskan `ChatDeepSeek` lewat `**kwargs`. Hanya dipakai `scripts/smoke_deepseek.py --probe-thinking`.

## Di mana lagi membaca

- Node map, bentuk state, pembagian peran: `.scratch/content-pipeline/spec.md` bagian "Implementation Decisions".
- Kosakata domain: `GLOSSARY.md`.
