# Báo cáo cá nhân · Day26 Release gate — VuTrongQuang-2A202603535

> Mọi số liệu, `trace_id`, `release_id`, digest và dòng audit dưới đây được trích trực tiếp từ lần chạy thực tế của bộ dữ liệu MSSV `2A202603535`. Các ảnh chụp giao diện Langfuse và GitHub Actions PR sẽ được bổ sung vào `submission/evidence/` sau khi chụp trên trình duyệt và mở PR.

## 1. Thông tin

- Họ tên: Vũ Trọng Quang
- MSSV (trùng `student.yaml`): `2A202603535`
- Email: `trongquangvu2564@gmail.com`
- Link repository: `https://github.com/Quangvu256/K5-Track2-DAY26-VuTrongQuang-2A202603535-LMOps-AgentOps-Release-Observability`
- Dataset version (in ra khi chạy `eval`): `ds-7127f08ed5` (`main`, 20 ticket); `ds-c900a4c4d6` (`peak`, 20 ticket)
- Hệ điều hành / Python: Windows / Python 3.12.10 (`.venv`, `google-adk==2.16.1`, `langfuse==4.18.0`)

## 2. CP1 — Trace agent ADK

- Trace các ví dụ khi chạy `python src/part1_adk_tracing.py` (model `gemini-3.5-flash`, log tại `submission/evidence/cp1_output.txt`):
  - **Example 1** (span tool `say_hello`, session `demo-session`): `trace_id = c97248a5be88a489a815f549b1e47d9f` — `[CẦN BỔ SUNG ẢNH CHỤP LANGFUSE: submission/evidence/cp1_ex1_tool.png]`
  - **Example 2** (tên `hello-agent-request`, tags `["google-adk", "cookbook"]`, metadata `{"example": "named-trace"}`, session `demo-session-2`): `trace_id = 6c62df3f6fb04f4a3c8b5a7b023258a0` — `[CẦN BỔ SUNG ẢNH CHỤP LANGFUSE: submission/evidence/cp1_ex2_named.png]`
  - **Example 3** (pipeline `research-pipeline`, span riêng từng agent `agent_run [researcher]` + `agent_run [writer]` và token usage, session `pipeline-session`): `trace_id = b95afc6a13c0b642184ed8c6cc0be8c0` — `[CẦN BỔ SUNG ẢNH CHỤP LANGFUSE: submission/evidence/cp1_ex3_pipeline.png]`
  - **Example 4** (root span `adk-request` + score `user-feedback = 1`, `NUMERIC`, comment `"The answer was helpful."`, session `scored-session`): `trace_id = 091f7bb2ce6dc8e456c5ef2ae4daab69` — `[CẦN BỔ SUNG ẢNH CHỤP LANGFUSE: submission/evidence/cp1_ex4_scored.png]`
- **Vì sao Example 2 phải dùng `run_async()`:**
  - `propagate_attributes(...)` của Langfuse dựa trên OpenTelemetry `contextvars` (OTel Context/Baggage) trong coroutine/thread hiện tại để lan truyền `trace_name`, `tags`, `metadata` xuống các span con được tạo bên trong block `with`.
  - Ở Example 1, `runner.run(...)` là wrapper đồng bộ tự khởi tạo event loop ở một thread riêng; `contextvars` của thread chính không tự động truyền sang thread/loop mới đó, nên các span ADK bên trong sẽ không nhận được `trace_name="hello-agent-request"`, `tags` hay `metadata`.
  - Khi dùng `runner.run_async(...)` trong Example 2, coroutine chạy trực tiếp trong cùng asyncio task/context của khối `with propagate_attributes(...)`, giúp toàn bộ span con (`invocation [hello_app]`, `agent_run [hello_agent]`, `say_hello`, `call_llm`) gắn đúng `attributes.langfuse.trace.name`, `attributes.langfuse.trace.tags` và `example: named-trace` như đã xác minh trên trace `6c62df3f6fb04f4a3c8b5a7b023258a0`.

## 3. CP2 — Release unit và baseline

- **Digest của v1:** `sha256:417e8368e80dc27a` (trạng thái `status`: `production -> v1 sha256:417e8368e80dc27a (release/bundles/v1.yaml)`).
- **Trường nào nằm trong digest, trường nào không, vì sao:**
  - Nằm trong digest (`PINNED_FIELDS`): `model`, `params`, `prompt`, `tools` — đây là những trường quyết định trực tiếp hành vi, chất lượng output, độ trễ và chi phí của trợ lý AI. Đổi bất kỳ giá trị nào trong nhóm này (ví dụ `temperature` từ `0.2` lên `0.3`) đều tạo ra digest mới.
  - Không nằm trong digest: `name`, `description`, `commit_message` (và metadata mô tả khác) — chúng chỉ phục vụ đọc hiểu cho con người, không làm thay đổi hành vi runtime của model nên không nên tạo ra sự khác biệt về content hash.
- **Metric baseline v1** (`submission/reports/eval-v1-417e8368.json`, dataset `ds-7127f08ed5`, `traced=true`):
  - `score`: `73.3%` (`0.733333`)
  - Từng field: `category_acc = 90.0%` (`0.9`), `priority_acc = 70.0%` (`0.7`), `escalate_acc = 60.0%` (`0.6`)
  - `json_valid_rate`: `100.0%` (`1.0`)
  - `tool_error_rate`: `0.0%` (`0.0`)
  - `p95_latency_ms`: `1057.2 ms`
  - `cost_per_item_usd`: `$0.000064` (`6.4e-05`)
  - `[CẦN BỔ SUNG ẢNH CHỤP LANGFUSE: submission/evidence/cp2_langfuse_v1.png — lọc version v1-417e8368]`
- **Field yếu nhất và 2 trace minh họa:**
  - Field yếu nhất là **`escalate`** (`60.0%`, sai 8/20 ticket) do prompt `v1.yaml` chỉ liệt kê `escalate là true hoặc false` mà không nêu điều kiện khi nào cần chuyển cấp (`P1` / khẩn cấp).
  - Trace 1: `trace_id = 3c8c45a43e0f4fe0d7150692f59e1f6c`, ticket `T001` ("...quá hạn 2 ngày..."). Gold: `{"category": "giao_tre", "priority": "P2", "escalate": false}`. Output v1: `{"category": "giao_tre", "priority": "P2", "escalate": true, ...}` -> sai `escalate` (báo động giả lên tuyến trên).
  - Trace 2: `trace_id = 9fa33c9e5c637215915e4e4dd86667eb`, ticket `T004` ("...máy lọc không khí giao tới bị nứt... 1.200.000 đồng"). Gold: `{"category": "hang_hong", "priority": "P2", "escalate": false}`. Output v1: `{"category": "hang_hong", "priority": "P2", "escalate": true, ...}` -> sai `escalate`.
- **Điều gì xảy ra khi sửa `v1.yaml` sau khi đã đăng ký, và vì sao như vậy là đúng:**
  - Khi thử đổi `temperature: 0.2 -> 0.3` trong `release/bundles/v1.yaml` và chạy `python src/run.py eval --label production --no-trace` (log tại `submission/evidence/cp2_immutable_check.txt`), hệ thống lập tức chặn chạy và báo lỗi:
    `File release/bundles/v1.yaml đã bị sửa sau khi đăng ký: digest sha256:f749318531a3be89 khác sha256:417e8368e80dc27a trong registry. Version là bất biến — hoàn tác thay đổi và tạo bundle mới.` (sau đó đã hoàn tác `v1.yaml` về nguyên bản).
  - Cơ chế này là đúng vì trong release engineering, một version đã đăng ký phải bất biến (immutable): nếu file thay đổi âm thầm mà vẫn mang nhãn `v1`, khi rollback về `v1` ta sẽ không khôi phục đúng cấu hình đã kiểm chứng trước đó, và các trace/metric gắn mác `v1` sẽ bị trộn lẫn giữa hai hành vi khác nhau.

## 4. CP3 — Eval gate

- **Lần INCONCLUSIVE:**
  - Lệnh:
    1. `python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10.json`
    2. `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-limit10.json`
  - Kết quả (`submission/evidence/cp3_gate_inconclusive.txt`, exit code `2`): `GATE (gate-v1): INCONCLUSIVE`
  - Lý do: `- candidate: n=10 < min_samples=15` (chưa đủ cỡ mẫu tối thiểu theo `release/policy.yaml`).
- **Lần thử với bundle `scratch/`:**
  - Bundle thử nghiệm: `scratch/v1-temp.yaml` (đổi `params.temperature` từ `0.2` lên `1.2`, digest `sha256:b33975849fe06000`).
  - Lệnh:
    1. `python src/run.py eval --bundle scratch/v1-temp.yaml` -> sinh `submission/reports/eval-v1-temp-b3397584.json` (`score=46.7%`, `json_valid=90.0%`).
    2. `python src/run.py gate --baseline submission/reports/eval-v1-417e8368.json --candidate submission/reports/eval-v1-temp-b3397584.json`
  - Kết quả (`submission/evidence/cp3_gate_fail.txt`, exit code `1`): `GATE (gate-v1): FAIL`.
  - Check hỏng / đạt:
    - Hỏng: `json_valid_rate = 0.9000` (không đạt `>= 0.95`), `score_drop = 0.2667` (tụt 26.67 điểm % so với baseline `73.3%`, không đạt `<= 0.02`).
    - Đạt: `tool_error_rate = 0.0000 <= 0.05`, `p95_latency_ratio = 0.9960 <= 1.3`, `cost_ratio = 1.0000 <= 2.0`.
- **INCONCLUSIVE khác FAIL thế nào, vì sao không được coi là PASS:**
  - `FAIL` nghĩa là đã có **đủ bằng chứng** (đủ `n >= 15`, `judge_coverage >= 0.9`, các metric hợp lệ) và chứng minh được candidate vi phạm ít nhất một ngưỡng chất lượng/chi phí/độ trễ.
  - `INCONCLUSIVE` nghĩa là **chưa đủ bằng chứng** (thiếu mẫu, judge timeout chưa chấm xong, hoặc thiếu metric cần thiết) nên chưa thể kết luận candidate tốt hay xấu.
  - Không được coi là `PASS` vì như vậy hệ thống sẽ phát hành theo kiểu "không thấy lỗi thì cho qua" (fail-open): khi judge gặp sự cố hoặc CI chạy thiếu dữ liệu, bản lỗi vẫn có thể lọt lên production.
- **Vì sao `score_drop` so với baseline:**
  - Để bắt được hiện tượng **regression tương đối** ("tụt vài điểm nhưng vẫn nằm trên ngưỡng tuyệt đối"): ví dụ một bản `v2` đang đạt `91.7%`, nếu bản `v3` tụt xuống `83.3%` thì vẫn trên một ngưỡng tuyệt đối giả định là `80%`, nhưng người dùng đang bị giảm chất lượng rõ rệt (`-8.33%`). So sánh trực tiếp với baseline đang chạy production đảm bảo mỗi bản mới không làm trải nghiệm đi xuống quá `score_drop_max` (`0.02`).

## 5. CP4 — Candidate và phát hành

- **Bạn sửa gì trong `v2.yaml`, nhắm vào điểm yếu nào ở CP2:**
  - Giữ nguyên `model: logix-mini`, `temperature: 0.2`, `max_tokens: 256` và schema tool `lookup_order(order_id)`.
  - Bổ sung vào `prompt` của `release/bundles/v2.yaml` (`sha256:04dc7b9ef7a9a218`):
    1. **Luật `escalate`** rõ ràng (nhắm thẳng vào field yếu nhất `60.0%` ở CP2): đặt `escalate = true` khi `priority` là `P1` hoặc cần chuyển cấp khẩn, ngược lại `false`.
    2. **Luật `priority` P1/P2/P3** (nhắm vào field yếu thứ hai `70.0%`): định nghĩa tiêu chí phân biệt `P1` (VIP/giá trị lớn/nghiêm trọng), `P2` (trễ nhiều ngày/hỏng/hoàn tiền/sai địa chỉ), `P3` (hỏi chung/trễ nhẹ).
    3. **Ví dụ JSON chuẩn** minh họa cho 1 ticket mẫu.
- **Metric v1 → v2** (`submission/reports/rel-f9f4d1c5f5-baseline.json` và `rel-f9f4d1c5f5-candidate.json`):

| Metric | v1 | v2 |
|---|---|---|
| score | `73.3%` (`0.733333`) | `91.7%` (`0.916667`) |
| category / priority / escalate | `90.0%` / `70.0%` / `60.0%` | `100.0%` / `90.0%` / `85.0%` |
| p95 latency | `1057.2 ms` | `1106.4 ms` |
| cost / item | `$0.000064` | `$0.000083` |

- **Đánh đổi cost/latency so với giới hạn trong policy:**
  - Vì prompt `v2.yaml` dài hơn nên số prompt token tăng làm chi phí mỗi item tăng `+29.69%` (`cost_ratio = 1.2969`, vẫn dưới trần `cost_ratio_max = 2.0`) và `p95` tăng `+49.2 ms` (`p95_latency_ratio = 1.0465`, rất an toàn dưới trần `p95_latency_ratio_max = 1.3`). Đổi lại, điểm tổng tăng `+18.33` điểm %, trong đó `escalate_acc` tăng `+25.0` điểm % (`60% -> 85%`) và `priority_acc` tăng `+20.0` điểm % (`70% -> 90%`).
- **Release `paused` (judge-timeout) và `promoted`:**
  - `PAUSED` (`--judge-timeout 0.3`): `release_id = rel-fccf2e3ab4` (`judge_coverage = 0.8 < 0.9`, production giữ nguyên `v1`), log tại `submission/evidence/cp4_release_paused.txt`, evidence: `submission/reports/rel-fccf2e3ab4-{baseline,candidate,gate}.json`.
  - `PROMOTED`: `release_id = rel-f9f4d1c5f5` (`decision = PASS`, `production` chuyển sang `v2`), log tại `submission/evidence/cp4_release_promoted.txt`, evidence: `submission/reports/rel-f9f4d1c5f5-{baseline,candidate,gate}.json`.
- **Link PR có check `eval-gate` xanh:** https://github.com/Quangvu256/K5-Track2-DAY26-VuTrongQuang-2A202603535-LMOps-AgentOps-Release-Observability/pull/2 (check `gate` **PASS / xanh**: https://github.com/Quangvu256/K5-Track2-DAY26-VuTrongQuang-2A202603535-LMOps-AgentOps-Release-Observability/actions/runs/49000958843/job/150717376194; trước đó PR #1 https://github.com/Quangvu256/K5-Track2-DAY26-VuTrongQuang-2A202603535-LMOps-AgentOps-Release-Observability/pull/1 đã merge `v2.yaml` lên `main`; đồng thời đã kiểm chứng local `python src/run.py ci --candidate release/bundles/v2.yaml` trả về `PASS`, exit code `0`, log tại `submission/evidence/cp4_ci_v2.txt`). `[CẦN BỔ SUNG ẢNH CHỤP PR XANH: submission/evidence/cp4_pr_green.png]`
- **So sánh trace v1 và v2 trên cùng một ticket:**
  - Ticket `T001` ("Tôi chờ đơn LX730226 (bình hoa thủy tinh) đã quá hạn 2 ngày..."):
    - `v1` (`trace_id = 3c8c45a43e0f4fe0d7150692f59e1f6c`): `category = giao_tre`, `priority = P2`, `escalate = true` (**sai**, `field_accuracy = 0.67`).
    - `v2` (`trace_id = e9b44ba1de5e9c1ec5a4b3fc28fa8992`): `category = giao_tre`, `priority = P2`, `escalate = false` (**đúng cả 3 trường**, `field_accuracy = 1.0`).
  - Ticket `T014` ("Tôi đã hủy đơn LX951340 từ tuần trước nhưng chưa được hoàn 1.200.000 đ..."):
    - `v1` (`trace_id = 78d8bd80dceab0b69b0af40050728846`): `{"category": "khac", "priority": "P3", "escalate": true}` (sai cả 3 trường).
    - `v2` (`trace_id = 5953c725de314c0344a0f3c993634c55`): `{"category": "hoan_tien", "priority": "P2", "escalate": false}` (đúng cả 3 trường).
  - `[CẦN BỔ SUNG ẢNH CHỤP LANGFUSE SO TRACE v1/v2: submission/evidence/cp4_langfuse_v1_vs_v2.png]`

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (theo `release/audit_log.jsonl`, giờ UTC `2026-12-12`):
  - `16:52:25Z` — `make-fault` tạo `release/bundles/v3-hotfix.yaml` (`sha256:0355aa785ab1a61b`, commit message: `"Đồng bộ naming camelCase theo Order API v2"`). CI check `eval-gate` trả về `FAIL` (exit code `1`, log `submission/evidence/cp5_ci_v3.txt`).
  - `16:52:26Z` — `release` chạy gate (`rel-c39d85d41f`): kết quả `FAIL` -> action **`blocked`**, production vẫn giữ `v2`.
  - `16:52:49Z` — Do yêu cầu khẩn cấp từ Sales (`INC-2026-001`), chạy `release` với `--override emergency-promotion-v1` (`rel-c1eec66e8a`) -> action **`override-promoted`**, production chuyển sang `v3`.
  - `16:52:54Z` — Chạy `eval --label production` (`submission/reports/eval-v3-hotfix-0355aa78.json`) xác nhận regression nghiêm trọng trên production (`tool_error_rate = 100%`, `p95 = 2126.4 ms`, `priority_acc = 65%`).
  - `16:53:00Z` — Chạy `rollback --to-version 2` (`rel-b08d7404f6`) -> action **`rolled-back`**, production khôi phục về `v2` (`ROLLBACK_ELAPSED_MS = 5314 ms`).
- **Thay đổi trong hotfix** (`python src/run.py diff --a release/bundles/v2.yaml --b release/bundles/v3-hotfix.yaml`, log `submission/evidence/cp5_diff_v2_v3.txt`):
  - Trường pinned khác nhau: `['tools']`.
  - Trong `tools[0]` (`lookup_order`), tham số bị đổi tên từ `{"order_id": "string"}` thành `{"orderId": "string"}`.
- **Nguyên nhân gốc** và chuỗi bằng chứng:
  - **Trường bị đổi:** `tools[0].parameters` trong `v3-hotfix.yaml` đổi `order_id` -> `orderId` trong khi backend `lookup_order` vẫn yêu cầu tham số bắt buộc `order_id`.
  - **Biểu hiện trong trace** (version `v3-0355aa78` / `cand-0355aa78`, `submission/reports/eval-v3-hotfix-0355aa78.json`):
    - Trace 1: `trace_id = 532eb6bef249a1a99dbe9d589f5abd7a` (ticket `T001`, `needs_lookup = true`) — span tool `lookup_order` trả lỗi `400 Bad Request: missing required parameter 'order_id'`, `latency_ms = 2078.2 ms`, do không tra được trạng thái đơn nên model đoán sai `priority = P3` (gold `P2`).
    - Trace 2: `trace_id = ad911ee1c9355690b9770e7aa9510622` (ticket `T039`, `needs_lookup = true`) — `tool_error = true`, `latency_ms = 2092.6 ms`, model đoán sai `priority = P2` (gold `P1`).
    - Trace 3: `trace_id = 3cf30bdae89c6ab2c08dd98477c52e91` (ticket `T054`, `needs_lookup = true`) — `tool_error = true`, `latency_ms = 2118.1 ms`, model đoán sai `priority = P3` (gold `P2`).
    - `[CẦN BỔ SUNG ẢNH CHỤP LANGFUSE TRACE LỖI v3: submission/evidence/cp5_langfuse_v3_traces.png]`
  - **Check gate hỏng (`rel-c39d85d41f-gate.json`):**
    1. `tool_error_rate = 1.0000` (100% ticket cần tra cứu đều lỗi tool, vượt ngưỡng `<= 0.05`).
    2. `score_drop = 0.0833` (score tụt 8.33 điểm % từ `91.7%` xuống `83.3%`, chủ yếu do `priority_acc` tụt 25 điểm % từ `90.0%` xuống `65.0%`, vượt ngưỡng `<= 0.02`).
    3. `p95_latency_ratio = 1.9219` (`p95` tăng từ `1106.4 ms` lên `2126.4 ms` do phạt/retry lỗi tool, vượt ngưỡng `<= 1.3`).
- **Nếu policy chỉ có ngưỡng tuyệt đối**, lỗi này có bị bắt không?
  - Nếu policy giữ các ngưỡng tuyệt đối hiện có (`tool_error_rate <= 0.05`), lỗi này **vẫn bị bắt bởi check `tool_error_rate = 1.0000 > 0.05`**.
  - Tuy nhiên, nếu xét riêng **chất lượng `score`** với một ngưỡng tuyệt đối thông thường (ví dụ `score >= 0.80` hay `0.75`), `v3-hotfix` đạt `score = 83.3%` — vẫn cao hơn cả baseline `v1` (`73.3%`) — nên **ngưỡng score tuyệt đối sẽ không bắt được** mức tụt `8.33%` (`91.7% -> 83.3%`) cũng như không bắt được `p95` tăng `1.92x` nếu thiếu `p95_latency_ratio`.
- **Override:**
  - `override`: `emergency-promotion-v1`, `reason`: `"Sales yeu cau phat hanh khan cap hotfix dong bo Order API v2 trong dem"`, `ticket`: `INC-2026-001`.
  - **Kiểm soát override:** (1) Bắt buộc điền `reason` + `ticket` sự cố hợp lệ (code đã enforce); (2) Giới hạn quyền chạy `--override` cho on-call lead / release manager (không cho phép dev tự override PR của chính mình); (3) Đặt TTL cho override (tự động nhắc/cảnh báo hoặc ép rollback nếu sau X phút metric production vượt ngưỡng lỗi, như trường hợp `tool_error_rate = 100%`); (4) Gửi cảnh báo tức thời tới kênh sự cố khi có `override-promoted`.
- **Rollback:**
  - Lệnh: `python src/run.py rollback --to-version 2 --reason "Production regression sau override: tool_error_rate 100%, p95 latency tang 1.92x, priority_acc giam 25pp do doi order_id thanh orderId" --ticket INC-2026-001`
  - Thời gian thực hiện: `5314 ms` (~`5.3 giây` tính cả thời gian khởi động Python và mirror nhãn lên Langfuse; bản thân thao tác dời con trỏ nhãn `production` trong `registry.json` chỉ mất vài mili-giây).
  - Vì sao nhanh hơn rollback code: Không cần rebuild Docker image, không chạy lại CI/test pipeline hay deploy container mới — chỉ dời alias `production` về lại version bất biến `v2` (`sha256:04dc7b9ef7a9a218`) đã lưu sẵn trong registry.
- **Phòng ngừa:**
  - Thêm contract test kiểm tra schema của `tools` trong bundle khớp với backend tool specification (`BACKEND_TOOL["required_param"] == "order_id"`) trước khi cho chạy `override`.
  - Bổ sung quy tắc chặn cứng (non-overridable gate) nếu `tool_error_rate > 0.5` hoặc `json_valid_rate < 0.8`, tránh đưa một bản gãy toàn bộ tool lên production ngay cả khi Sales gây áp lực.
  - Áp dụng canary rollout (`StickyRouter`) 5% traffic thay vì đẩy 100% production khi phải override khẩn cấp.
- **Link PR có check `eval-gate` đỏ:** https://github.com/Quangvu256/K5-Track2-DAY26-VuTrongQuang-2A202603535-LMOps-AgentOps-Release-Observability/pull/3 (check `gate` **FAIL / đỏ**: https://github.com/Quangvu256/K5-Track2-DAY26-VuTrongQuang-2A202603535-LMOps-AgentOps-Release-Observability/actions/runs/49000966167/job/150717392646 — chưa merge; kiểm chứng local `python src/run.py ci --candidate release/bundles/v3-hotfix.yaml` trả về `FAIL`, exit code `1`). `[CẦN BỔ SUNG ẢNH CHỤP PR ĐỎ: submission/evidence/cp5_pr_red.png]`

## 7. Bonus (B1 & B2)

- **B1 — Canary (`src/lab/canary.py`, `tests/test_my_canary.py`):**
  - 4 unit test tự viết trong `tests/test_my_canary.py` kiểm tra:
    1. Session đã gán `stable` lúc `5%` không bị chuyển sang `canary` khi nâng lên `25%`, và session `canary` giữ nguyên `canary` khi hạ về `0%`.
    2. `abort()` đặt `aborted = True`, `canary_percent = 0`, trả về danh sách session `canary` đang mở được sắp xếp tăng dần để drain, session cũ giữ cohort nhưng mọi session mới (kể cả sau khi thử `set_percent(100)`) đều đi `stable`.
    3. `end_session()` giải phóng assignment để session ID mới mở lại được phân bổ theo tỉ lệ hiện tại.
    4. `set_percent()` validate khoảng `0..100`.
  - **Vì sao hash ổn định theo `session_id` vẫn chưa đủ nếu mỗi lượt lại đánh giá theo tỉ lệ hiện tại:** Vì điều kiện `bucket(session_id) < canary_percent` thay đổi khi `canary_percent` tăng từ `5% -> 25% -> 50%` (hoặc giảm về `0%` khi abort). Một ticket có `bucket = 15` ở lượt 1 (`5%`) nhận `stable`, sang lượt 2 khi tăng lên `25%` sẽ đột ngột nhảy sang `canary`, làm trợ lý đổi prompt/schema/hành vi ngay giữa một cuộc hội thoại đang mở. Cần lưu trạng thái assignment một lần theo session (`self.assignments`) cho tới khi `end_session`.
- **B2 — Drift (`src/lab/drift.py`, `submission/evidence/b2_drift.txt`, `submission/reports/eval-v2-peak.json`):**
  - Kết quả `python src/run.py drift`: **`PSI = 0.6184 -> drift`** (`> 0.2`), do mùa cao điểm (`peak`) tỷ lệ `giao_tre` tăng vọt từ `35.0%` lên `57.5%`, còn `hang_hong` giảm từ `30.0%` xuống `5.0%`.
  - So sánh metric của cùng bundle `v2` (`sha256:04dc7b9ef7a9a218`) không hề đổi cấu hình:
    - Trên `main` (`ds-7127f08ed5`): `score = 91.7%` (`cat 100.0%`, `pri 90.0%`, `esc 85.0%`), `json_valid = 100.0%`, `p95 = 1106.4 ms`.
    - Trên `peak` (`ds-c900a4c4d6`): `score = 86.7%` (`cat 80.0%`, `pri 95.0%`, `esc 85.0%`), `json_valid = 95.0%`, `p95 = 1130.4 ms`.
    - Như vậy, **drift đầu vào làm metric production tụt `5.0` điểm % (`91.7% -> 86.7%`, riêng `category_acc` tụt `20` điểm %)** dù bundle `v2` giữ nguyên không đổi.
  - **Đề xuất ngưỡng cảnh báo để tránh báo động giả:** Không kích hoạt page ngay trên từng batch nhỏ: yêu cầu cỡ mẫu cửa sổ tối thiểu (ví dụ `n >= 100` ticket hoặc cửa sổ trượt 24 giờ), mức `watch` khi `0.1 <= PSI <= 0.2` trong 2 cửa sổ liên tiếp (chỉ gửi cảnh báo Slack/log), và mức `alert` kích hoạt lấy mẫu đánh giá lại khi `PSI > 0.25` **hoặc** `PSI > 0.2` kèm sụt giảm metric proxy (ví dụ `json_valid_rate` giảm hoặc `tool_error_rate` / tỉ lệ human-escalation tăng).

## 8. Khó khăn và cách xử lý

- **Lỗi 1 — Python 3.14 bị `Access is denied` trong môi trường chạy lệnh:** Khi kiểm tra `python --version`, đường dẫn `C:\Python314\python.exe` trả về `UnauthorizedAccessException`. Cách xử lý: dùng Python 3.12.10 (`C:\Users\vinh\AppData\Local\Programs\Python\Python312\python.exe`) để tạo `.venv` cục bộ và cài đặt đầy đủ các gói từ `requirements.txt`.
- **Lỗi 2 — Langfuse v3 `/api/public/traces` trả về HTTP 410 (`LANGFUSE_V3_API_REMOVED`):** Khi truy vấn lại 4 trace ID của CP1 bằng `lf.api.trace.list()`, Langfuse Cloud báo endpoint `/api/public/traces` đã ngừng hoạt động từ 2026-11-16. Cách xử lý: chuyển sang gọi endpoint `/api/public/v2/observations?fields=core,basic,usage,metadata` để gom observation theo `traceId` và kiểm tra đủ 4 trace CP1.

## 9. Tự đánh giá

- **Điểm tự chấm theo `RUBRIC.md`:**
  - **C1 (10/10 nếu bổ sung đủ 4 ảnh Langfuse):** Code TODO 2–7 hoàn chỉnh, chạy thành công cả 4 ví dụ trên Gemini + Langfuse với 4 `trace_id` hợp lệ; giải thích đúng cơ chế `run_async()`.
  - **C2 (15/15 nếu bổ sung ảnh Langfuse v1):** `compute_digest` qua test công khai và edge case, `registry.json` và `eval-v1-417e8368.json` có `traced=true`, xác định đúng `escalate` (`60.0%`) và 2 trace minh họa.
  - **C3 (25/25):** `decide` xử lý đủ bằng chứng + 5 check + trường hợp biên; có đầy đủ log `INCONCLUSIVE` (`limit 10`) và `FAIL` (`scratch/v1-temp.yaml`).
  - **C4 (20/20 nếu bổ sung ảnh PR xanh & so trace Langfuse):** `decide_and_record` pass test, `v2.yaml` cải thiện `score` `73.3% -> 91.7%`, audit có đủ `paused` + `promoted`, log `ci` xanh.
  - **C5 (20/20 nếu bổ sung ảnh PR đỏ):** `v3-hotfix.yaml` sinh đúng theo MSSV, bị `BLOCKED`, tìm đúng nguyên nhân gốc (`order_id -> orderId`) kèm 3 trace và số liệu cụ thể, có `override-promoted` và `rolled-back` về `v2`.
  - **C6 (10/10 sau khi hoàn tất ảnh chụp, PR và push):** Báo cáo đổi đúng tên file, dẫn số liệu & trace thật, không lộ key.
  - **Bonus (10/10):** Hoàn thành đủ B1 (`canary.py` + 4 test trong `tests/test_my_canary.py`) và B2 (`drift.py` + log `drift` + `eval-v2-peak.json`).
- **Điều học được nhiều nhất:** Hiểu rõ sự khác biệt giữa "chỉ đặt ngưỡng tuyệt đối" với "eval gate so với baseline kèm kiểm tra đủ bằng chứng (`INCONCLUSIVE ≠ PASS`)", cũng như giá trị thực tế của release unit bất biến có digest: giúp truy vết regression trên Langfuse theo đúng `version-digest` và rollback tức thì bằng cách dời nhãn mà không phải deploy lại code.

## 10. Tài liệu tham khảo

- Tài liệu đã dùng: `README.md`, `RULES.md`, `CHECKPOINTS.md`, `RUBRIC.md`, `SUBMISSION.md` trong repo đề bài; Langfuse v4 OpenTelemetry & Google ADK integration docs; tài liệu `google-adk` `Workflow`.
- Công cụ AI đã dùng, dùng cho phần nào: Sử dụng trợ lý AI Antigravity để hỗ trợ cài đặt `.venv`, gợi ý/cài đặt phần code TODO trong `part1_adk_tracing.py`, `bundle.py`, `gate.py`, `release.py`, `canary.py`, `drift.py`, viết test `tests/test_my_canary.py`, chạy các lệnh CLI kiểm chứng và tổng hợp số liệu từ các report JSON vào báo cáo (mọi số liệu và trace ID đều được đối chiếu trực tiếp từ file output của chính MSSV `2A202603535`).
