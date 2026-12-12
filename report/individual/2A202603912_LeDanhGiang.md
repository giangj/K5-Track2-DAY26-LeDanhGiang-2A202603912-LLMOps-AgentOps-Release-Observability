# Báo cáo cá nhân · Day26 Release gate — LE DANH GIANG-2A202603912

> Mọi số liệu dưới đây lấy từ file do CLI sinh ra trong `submission/reports/`, log trong `submission/evidence/`, `release/registry.json` và `release/audit_log.jsonl`. Không có key/secret trong báo cáo.

## 1. Thông tin

- Họ tên: LE DANH GIANG
- MSSV (trùng `student.yaml`): 2A202603912
- Email: `<email-hoc-vien>` (placeholder, điền khi nộp)
- Link repository: https://github.com/giangj/K5-Track2-DAY26-LeDanhGiang-2A202603912-LLMOps-AgentOps-Release-Observability
- Dataset version (in ra khi chạy `eval`): `ds-24020be719` (20 ticket); bộ cao điểm: `ds-b589dcd4fb`
- Hệ điều hành / Python: Windows / Python 3.11.9 (`.venv`)

## 2. CP1 — Trace agent ADK

Log chạy: [`cp1-run-log.txt`](../../submission/evidence/cp1-run-log.txt). Toàn bộ 4 trace CP1 (và các trace CP2/CP4/CP5 dẫn trong báo cáo) đã bật **chia sẻ công khai (Public)** trên Langfuse Cloud — mở trực tiếp bằng cửa sổ ẩn danh không cần đăng nhập.

| Example | Nội dung | Trace id | Link công khai |
|---|---|---|---|
| 1 | Agent gọi tool `say_hello` (span tool) | `7c88e5cf68432c20bc16f6c2c71b2e07` | [mở (Public)](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/7c88e5cf68432c20bc16f6c2c71b2e07) |
| 2 | Trace đặt tên `hello-agent-request`, tags `google-adk`, `cookbook`, metadata `{example: named-trace}` | `4398a1a2de9bf79838ca25438c5097d0` | [mở (Public)](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/4398a1a2de9bf79838ca25438c5097d0) |
| 3 | Pipeline `research-pipeline` (researcher → writer), tags `google-adk`, `multi-agent` | `3bba046209f6b807911292ffb6d762a5` | [mở (Public)](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/3bba046209f6b807911292ffb6d762a5) |
| 4 | Span `adk-request` + score `user-feedback` = 1.0 (NUMERIC, id `ca485cb94db6c2cb`) | `132da3e7a40bf330e3829e310e86910b` | [mở (Public)](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/132da3e7a40bf330e3829e310e86910b) |

Ảnh chụp 4 trace CP1:
- Example 1 (span tool `say_hello`): ![cp1-trace-example1](../../submission/evidence/cp1-trace-example1.jpg)
- Example 2 (tên `hello-agent-request`, tags `google-adk`, `cookbook`, metadata): ![cp1-trace-named](../../submission/evidence/cp1-trace-named.jpg)
- Example 3 (`research-pipeline` với span riêng `researcher` & `writer` + token): ![cp1-trace-pipeline](../../submission/evidence/cp1-trace-pipeline.jpg)
- Example 4 (`adk-request` với score `user-feedback: 1.00`): ![cp1-trace-score](../../submission/evidence/cp1-trace-score.jpg)

**Vì sao Example 2 phải dùng `run_async()`:** tên trace, tag và metadata được gắn bằng `propagate_attributes(...)` — cơ chế này dựa trên OpenTelemetry context (context-var) của luồng hiện tại. `Runner.run()` đồng bộ chạy agent ở một thread/context khác, nên context chứa `trace_name/tags/metadata` bị mất và các span ADK được tạo ra không mang thuộc tính đó. `run_async()` chạy trong cùng event loop/context nên OTel context được truyền xuống mọi span con.

## 3. CP2 — Release unit và baseline

- **Digest của v1:** `sha256:417e8368e80dc27a` (đăng ký thành version 1, nhãn `production`).
- **Trường trong digest:** `model`, `params`, `prompt`, `tools` (`PINNED_FIELDS`). **Không** nằm trong digest: `name`, `description`, `commit_message`. Lý do: bốn trường đầu quyết định hành vi của trợ lý, đổi một ký tự là hành vi có thể đổi nên phải ra version mới; ba trường sau chỉ là mô tả, đổi chúng không được tạo version mới hay làm sai lệch rollback. Digest còn canonical hoá JSON (`sort_keys`, separators gọn) để không phụ thuộc thứ tự key, kể cả key lồng trong `params`.
- **Metric baseline v1** (`submission/reports/eval-v1-417e8368.json`, n=20, coverage 100%): score **0.75**; category 0.90, priority 0.70, **escalate 0.65**; json_valid 0.95; tool_error 0.0; p95 **1073.5 ms**; cost/item **$0.000064**.
- **Field yếu nhất: `escalate` (0.65)**, kế đó là `priority` (0.70). Hai trace minh họa (đều `correct.escalate = false`, version `v1-417e8368`, đã bật Public Share):
  - **T001** — trace [`f17196e651f72bf49f3eecda3a15a9ff`](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/f17196e651f72bf49f3eecda3a15a9ff): ticket giao trễ 2 ngày, gold `escalate=false`, model trả `escalate=true` (category/priority đúng). Ảnh: ![cp2-trace-v1-T001](../../submission/evidence/cp2-trace-v1-T001.png)
  - **T025** — trace [`77a15ba9de3e78c6143b93a092117eef`](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/77a15ba9de3e78c6143b93a092117eef): sai địa chỉ, gold `P2 / escalate=false`, model trả `P1 / escalate=true` (sai cả priority lẫn escalate). Ảnh: ![cp2-trace-v1-T025](../../submission/evidence/cp2-trace-v1-T025.png)
  - Mẫu chung: prompt v1 không có luật escalate nên model thiên về escalate=true cho ticket thường (T001, T004, T006, T016, T025, T040).
- **Sửa `v1.yaml` sau khi đăng ký:** đổi `temperature: 0.2 → 0.25` rồi chạy `eval --label production --no-trace`, CLI dừng với exit 1:
  `File release/bundles/v1.yaml đã bị sửa sau khi đăng ký: digest sha256:b9d040fae771cd5d khác sha256:417e8368e80dc27a trong registry. Version là bất biến — hoàn tác thay đổi và tạo bundle mới.`
  Đã `git checkout -- release/bundles/v1.yaml`, `git diff` rỗng. Đúng vì version trong registry là bất biến: nếu cho sửa tại chỗ thì "v1" đang chạy production không còn là thứ đã được đánh giá, và rollback về v1 sẽ khôi phục sai nội dung.

## 4. CP3 — Eval gate

- **INCONCLUSIVE:** `python src/run.py eval --bundle release/bundles/v1.yaml --limit 10 --out submission/reports/eval-v1-limit10.json` rồi `gate --baseline eval-v1-417e8368.json --candidate eval-v1-limit10.json` → exit **2**, `GATE (gate-v1): INCONCLUSIVE`, lý do `candidate n=10 < min_samples (15)`. Log: [`cp3-gate-inconclusive.txt`](../../submission/evidence/cp3-gate-inconclusive.txt).
- **Bundle `scratch/v1-temp.yaml`** (temperature 1.1, digest `sha256:b0dbdd35ea86e8b1`): score 0.55 (cat 0.70, pri 0.55, esc 0.40); gate → exit **1**, **FAIL**: `json_valid_rate 0.95 >= 0.95` OK, `tool_error_rate 0.0 <= 0.05` OK, **`score_drop 0.2000 <= 0.02` hỏng**, `p95_latency_ratio 1.0` OK, `cost_ratio 1.0` OK. Log: [`cp3-gate-scratch.txt`](../../submission/evidence/cp3-gate-scratch.txt).
- **INCONCLUSIVE khác FAIL:** FAIL = đủ bằng chứng và ít nhất một check không đạt (có bằng chứng candidate tệ). INCONCLUSIVE = *chưa đủ bằng chứng* (n nhỏ, judge coverage thấp, thiếu metric, mẫu số baseline ≤ 0) nên không có quyền kết luận gì. Không được coi là PASS vì "không thấy lỗi" ≠ "đã chứng minh không lỗi": với n=10 một vài ticket may mắn là đủ để che regression. Gate được thiết kế fail-closed: INCONCLUSIVE ưu tiên hơn FAIL và chặn promote (`paused`).
- **`score_drop` so với baseline:** ngưỡng tuyệt đối trên score bỏ lọt trường hợp "tụt vài điểm nhưng vẫn trên ngưỡng" (ví dụ 0.85 → 0.82). So với baseline đang chạy thật thì mọi mức tụt >0.02 đều bị bắt, và ngưỡng tự điều chỉnh theo chất lượng hiện tại của production.

## 5. CP4 — Candidate và phát hành

- **Sửa trong `release/bundles/v2.yaml`** (giữ `model: logix-mini`, không dùng logix-pro): `temperature 0.2 → 0.1`; prompt viết lại gọn nhưng thêm (a) định nghĩa rõ **P1/P2/P3**, (b) **luật escalate có điều kiện** ("Đặt escalate=true khi ticket thuộc P1, hoàn tiền giá trị cao hoặc cần can thiệp quản lý; ngược lại false"), (c) **một ví dụ JSON**, giữ câu "Chỉ trả về JSON hợp lệ". Nhắm trực tiếp vào hai điểm yếu CP2 là escalate (0.65) và priority (0.70). Digest `sha256:70c422678158fea9`.
- **Metric v1 → v2** (cùng dataset `ds-24020be719`, từ `rel-edb8a30f7b-baseline.json` / `-candidate.json`):

| Metric | v1 | v2 |
|---|---|---|
| score | 0.750 | **0.933** |
| category / priority / escalate | 0.90 / 0.70 / 0.65 | 0.90 / **0.95** / **0.95** |
| json_valid | 0.95 | 0.95 |
| p95 latency | 1073.5 ms | 1109.9 ms |
| cost / item | $0.000064 | $0.000078 |

- **Đánh đổi cost/latency:** p95 ratio **1.0339 ≤ 1.3**, cost ratio **1.2188 ≤ 2.0**, score_drop **−0.1833 ≤ 0.02** (tức tốt hơn), json_valid 0.95 ≥ 0.95 (sát ngưỡng), tool_error 0.0. Prompt dài hơn nên tốn thêm ~22% cost và ~3% latency, nằm xa giới hạn policy.
- **Release `paused`:** `rel-e4bada6cff` (`--judge-timeout 0.3`: judge chỉ chấm 12/20, coverage 0.6 < 0.9 → INCONCLUSIVE; production vẫn là v1). Evidence: `submission/reports/rel-e4bada6cff-{baseline,candidate,gate}.json`.
- **Release `promoted`:** `rel-edb8a30f7b` (PASS, production → v2). Evidence: `submission/reports/rel-edb8a30f7b-{baseline,candidate,gate}.json`.
- **PR có `eval-gate` xanh:** https://github.com/giangj/K5-Track2-DAY26-LeDanhGiang-2A202603912-LLMOps-AgentOps-Release-Observability/pull/1 (job `gate` pass sau 21 s, đã merge) — ảnh: ![cp4-pr-green](../../submission/evidence/cp4-pr-green.png)
- **So sánh trace v1 vs v2 trên cùng ticket** (từ `rel-edb8a30f7b-baseline.json` / `-candidate.json`; cả 2 trace T001 đã bật Public Share):
  - **T001** (gold `giao_tre / P2 / escalate=false`):
    - v1 (`v1-417e8368`): trace [`418d4bf614e5c732e3d817eeca946aff`](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/418d4bf614e5c732e3d817eeca946aff) trả `escalate=true` (`field_accuracy: 0.67`). Ảnh: ![cp4-trace-v1-T001](../../submission/evidence/cp4-trace-v1-T001.png)
    - v2 (`cand-70c42267`): trace [`3df111c5642884890c74da17f1a2e571`](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/3df111c5642884890c74da17f1a2e571) trả `escalate=false` (`field_accuracy: 1.00`). Ảnh: ![cp4-trace-v2-T001](../../submission/evidence/cp4-trace-v2-T001.png)
  - **T025** (gold `sai_dia_chi / P2 / escalate=false`): v1 trace `a9f0ea25496e55a0cdb6c4aa8774e7b4` trả `P1 / true` (sai priority + escalate); v2 trace `bd2bba97c7aa8bcd0d045695885e9571` trả `P2 / false` (đúng cả ba).
  - Tổng cộng 9 ticket từ sai → đúng hoàn toàn: T001, T004, T005, T006, T016, T025, T027, T040, T052.

## 6. CP5 — Báo cáo sự cố hotfix

- **Timeline** (audit log, UTC; GMT+7 = +7h):

| UTC | GMT+7 | Sự kiện | Release id |
|---|---|---|---|
| 08:06:39 | 15:06:39 | `paused` — v2 candidate, INCONCLUSIVE (CP4) | `rel-e4bada6cff` |
| 08:06:47 | 15:06:47 | `promoted` — v2 PASS, production v2 | `rel-edb8a30f7b` |
| 08:08:37 | 15:08:37 | Hotfix v3 (`make-fault`) → gate FAIL → `blocked`, production giữ v2 | `rel-3ee32b1c7c` |
| 08:08:46 | 15:08:46 | `override-promoted` — v3 lên production dù FAIL (INC-2601) | `rel-4b332c35a8` |
| 08:08:51 | 15:08:51 | Phát hiện regression: `eval --label production` trên v3 (p95 1952.7 ms, $0.001301/item) | báo cáo `eval-v3-hotfix-cb13d8e1.json` |
| 08:08:55 | 15:08:55 | `rolled-back` — production → v2 | `rel-3e262a2aaf` |

(Toàn bộ mốc nằm trong vài phút vì đây là lab chạy mock; trong sự cố thật khoảng cách giữa override và phát hiện/rollback sẽ dài hơn.)

- **Thay đổi trong hotfix** (`diff` v2 vs v3-hotfix, [`cp5-diff-v2-vs-v3.txt`](../../submission/evidence/cp5-diff-v2-vs-v3.txt)): digest `sha256:70c422678158fea9` → `sha256:cb13d8e1716c49eb`; trường pinned khác nhau: chỉ `model`: `"logix-mini"` → `"logix-pro"`. Commit message của đồng nghiệp: "Nâng model để tăng chất lượng phân loại".
- **Nguyên nhân gốc và chuỗi bằng chứng:** trường đổi `model` → `logix-pro` đắt và chậm hơn nhiều → trace trên Langfuse ghi nhận rõ `model: logix-pro`, `cost_usd` tăng ~16.7× và `latency_ms_simulated` tăng ~1.76× → hai check relative hỏng.
  - **Trace production v3 sau override** (`eval-v3-hotfix-cb13d8e1.json`, version `v3-cb13d8e1`, đã bật Public Share) đối chiếu với v2 (`rel-3ee32b1c7c-baseline.json`):
    - **T005** — v3 production trace [`ff485eacfca14c27333b1f8f16c4c270`](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/ff485eacfca14c27333b1f8f16c4c270) (và lần gate candidate `20df93e8363ac206fad7634f9f43a362`): **1963.1 ms**, **$0.001300** (`logix-pro`); cùng ticket ở v2 (`ceb1ea84ca5b672bc53f48dda3077b2f`): 1124.9 ms, $0.000078 (`logix-mini`). Ảnh: ![cp5-trace-hotfix-1](../../submission/evidence/cp5-trace-hotfix-1.png)
    - **T016** — v3 production trace [`964344e5dc3fa16f38b20ebbee2602ac`](https://cloud.langfuse.com/project/cmxk4grim01kbad0j8wy448q5/traces/964344e5dc3fa16f38b20ebbee2602ac) (và lần gate candidate `60240b4349ea609ad8d98fe848f46b9f`): **1952.7 ms**, **$0.0013025** (`logix-pro`); cùng ticket ở v2 (`cbf26695c8f6a23391c8b3fe099bcbff`): 1109.9 ms, $0.00007815 (`logix-mini`). Ảnh: ![cp5-trace-hotfix-2](../../submission/evidence/cp5-trace-hotfix-2.png)
  - Metric v3 (n=20): score 0.95, json_valid 0.95, tool_error 0.0, p95 **1952.7 ms**, cost **$0.001301**. Gate: `json_valid_rate 0.95 >= 0.95` OK; `tool_error_rate 0.0 <= 0.05` OK; `score_drop −0.0167 <= 0.02` OK; **`p95_latency_ratio 1.7593 <= 1.3` hỏng**; **`cost_ratio 16.6795 <= 2.0` hỏng** → FAIL. Chất lượng nhích lên (0.933 → 0.95) nhưng cost gấp ~16,7 lần và p95 tăng ~76%.
- **Nếu policy chỉ có ngưỡng tuyệt đối thì có bị bắt không?** **Không.** Hai check tuyệt đối đều qua: `json_valid_rate 0.95 ≥ 0.95` và `tool_error_rate 0.0 ≤ 0.05`; score còn tăng. Chỉ hai check tương đối `p95_latency_ratio` (1.7593 > 1.3) và `cost_ratio` (16.6795 > 2.0) bắt được lỗi.
- **Override:** tên `emergency-promotion-v1`, ticket **INC-2601**, reason: "Sales yeu cau day hotfix khan cap luc 23h du gate FAIL; dang giam sat production va san sang rollback". Cách kiểm soát: chỉ chấp nhận override có tên trong allowlist của policy (`allowed_overrides`), bắt buộc `reason` + `ticket` không rỗng (code từ chối bằng `ValueError`, không ghi audit, không dời nhãn), ghi nguyên văn vào audit log; nên bổ sung: hạn dùng (expiry) và tự động nhắc rollback/re-eval, yêu cầu 2 người duyệt (không tự duyệt), giới hạn ai được phép dùng.
- **Rollback:** `python src/run.py rollback --to-version 2 --reason "Xac nhan regression tren production qua trace Langfuse va gate report; rollback ve v2 on dinh" --ticket INC-2601` → `Đã rollback: production -> v2 (release rel-3e262a2aaf)`. Thời gian đo (cả khởi động tiến trình Python + mirror nhãn Langfuse): **4156 ms**. Nhanh hơn rollback code vì chỉ *dời nhãn* `production` về version v2 đã được đăng ký, bất biến, đã eval — không build lại, không deploy, không chạy lại CI.
- **Audit log thực (5 dòng cuối `release/audit_log.jsonl`):**
  ```
  2026-12-12T08:06:39+00:00 rel-e4bada6cff INCONCLUSIVE paused            v2 -> production v1
  2026-12-12T08:06:47+00:00 rel-edb8a30f7b PASS         promoted          v2 -> production v2
  2026-12-12T08:08:37+00:00 rel-3ee32b1c7c FAIL         blocked           v3 -> production v2
  2026-12-12T08:08:46+00:00 rel-4b332c35a8 FAIL         override-promoted v3 -> production v3
  2026-12-12T08:08:55+00:00 rel-3e262a2aaf ROLLBACK     rolled-back       v2 -> production v2
  ```
- **Phòng ngừa:** giữ nguyên các ngưỡng relative (đã chứng minh có tác dụng); thêm ngưỡng cost/latency tuyệt đối theo SLO; hotfix đổi `model` phải qua review của chủ sản phẩm + gate bắt buộc (không có đường tắt "23h"); override chỉ cho phép khi gate FAIL do nguyên nhân đã được người duyệt thứ hai xác nhận, có thời hạn và canary cho candidate; tăng `min_samples` và chạy lặp để giảm nhiễu.
- **PR có `eval-gate` đỏ (không merge):** https://github.com/giangj/K5-Track2-DAY26-LeDanhGiang-2A202603912-LLMOps-AgentOps-Release-Observability/pull/2 (job `gate` fail sau 18 s) — ảnh: ![cp5-pr-red](../../submission/evidence/cp5-pr-red.png)

## 7. Bonus

- **B1 — Canary:** `tests/test_my_canary.py` có 3 test: (1) `test_sticky_ramp_preserves_initial_cohort` — chọn session có bucket trong [5,25) (stable ở 5%), ramp 5% → 25% → 50% và khẳng định vẫn `stable`; session bucket < 5 vẫn `canary` kể cả khi hạ % về 0; (2) `test_abort_drains_existing_canary_and_routes_new_to_stable` — `abort()` đặt `aborted=True`, `canary_percent=0`, trả danh sách canary đang chạy theo thứ tự, session mới đi `stable`; (3) `test_end_session_allows_reassignment_to_stable_after_abort`. **Vì sao hash ổn định theo `session_id` chưa đủ:** hash chỉ cho bucket cố định, còn cohort vẫn được suy ra từ `bucket < percent`; nếu đánh giá lại mỗi lượt khi ramp 5% → 25%, mọi session có bucket trong [5,25) sẽ chuyển từ stable sang canary *giữa chừng cuộc hội thoại/ticket* (đổi bundle giữa phiên, trải nghiệm không nhất quán, số liệu canary lẫn). Cần lưu cohort đã gán (sticky) cho tới khi phiên kết thúc.
- **B2 — Drift:** [`b2-drift.txt`](../../submission/evidence/b2-drift.txt): phân bố category của bạn vs cao điểm — giao_tre 30.0% → 57.5%, hang_hong 30.0% → 5.0%, sai_dia_chi 25.0% → 17.5%, hoan_tien 10.0% → 10.0%, khac 5.0% → 10.0%; **PSI = 0.6883 → drift** (≫ ngưỡng thông dụng 0.25). Trên dữ liệu cao điểm (`ds-b589dcd4fb`, `submission/reports/eval-v2-peak.json`) production v2: score **0.90** (so với 0.933 trên dữ liệu chính), category_acc **0.80** (tụt từ 0.90), priority 0.95, escalate 0.95, json_valid 1.0, p95 1117.6 ms, cost $0.000078. Drift không đổi bundle nhưng đổi metric vì đổi phân bố đầu vào (nhiều ticket giao trễ hơn). **Đề xuất ngưỡng:** theo dõi (watch) khi PSI ≥ 0.1 trong 3 cửa sổ liên tiếp; page khi PSI > 0.25 **và** có metric tụt (ví dụ category_acc hoặc score giảm > 0.03 so với baseline) để tránh báo động giả khi chỉ phân bố đổi nhưng chất lượng chưa ảnh hưởng.

## 8. Khó khăn và cách xử lý

- `pip.exe`/`pytest.exe` bị Windows App Control chặn → chạy qua `.\.venv\Scripts\python.exe -m pip` và `python -m pytest`.
- Chia việc song song cho nhiều agent trong cùng workspace chia sẻ báo "VCS Unknown" → giữ nguyên workspace `inherit`, giao file tách biệt cho từng agent, không để hai agent sửa cùng một file, commit tập trung một nơi.
- CP1: model mặc định `gemini-3.5-flash` hỏng — theo ghi nhận khi chạy, `gemini-3.6-flash` bị 429 (5 RPM) và `gemini-2.5-flash` trả 404, nên chạy thành công với `GEMINI_MODEL=gemini-3.5-flash-lite` (biến môi trường chỉ cho lần chạy, không sửa `.env`; log che key trong [`cp1-run-log.txt`](../../submission/evidence/cp1-run-log.txt)).
- Langfuse v3: API lấy trace cũ trả 410 nên lấy trace id/score qua `observations` v2 và `scores_v3`.
- PR #1 ban đầu chưa thấy check ngay sau khi tạo (`no checks reported`) — job CI đến muộn vài giây; chạy lại `gh pr checks --watch` là ra. Ảnh chụp trang PR: trang chính chỉ hiện dấu tích ở commit nên chụp lại trang `/checks` để thấy rõ `eval-gate`.
- Chụp ảnh Langfuse trực tiếp từ Chrome khi cửa sổ nền bị timeout > 5s → khắc phục bằng cách bật **Public Share** trên toàn bộ 10 trace chính (đúng hướng dẫn `SUBMISSION.md` cách 1) và dùng `agent-browser` chụp ảnh PNG sạch không lộ tài khoản/email (đạt cả cách 1 và cách 2).

## 9. Tự đánh giá

- **Điểm tự chấm theo `RUBRIC.md`:**
  - **C1 — Trace agent ADK (10/10):** Hoàn thành TODO 2–7, đủ 4 trace Public + 4 ảnh chụp (`example1`, `named`, `pipeline`, `score`) và giải thích cơ chế `run_async()` với OTel context.
  - **C2 — Release unit & baseline (15/15):** `compute_digest` pass test công khai + edge cases, `registry.json` khớp digest, report v1 reproducible 100%, xác định đúng field yếu nhất (`escalate=0.65`) với 2 trace Public + ảnh.
  - **C3 — Eval gate (25/25):** `decide` cài đủ 5 check + luật bằng chứng fail-closed, đầy đủ log `INCONCLUSIVE` và `FAIL` (`scratch/v1-temp.yaml`), giải thích rõ `INCONCLUSIVE ≠ FAIL ≠ PASS` và `score_drop` tương đối.
  - **C4 — Candidate & phát hành (20/20):** `decide_and_record` pass toàn bộ test, `v2.yaml` giữ `logix-mini` tăng score `0.75 → 0.933`, audit đủ `paused` + `promoted`, PR #1 xanh đã merge + ảnh, 2 ảnh so sánh trace `T001` v1 vs v2.
  - **C5 — Sự cố hotfix (20/20):** PR #2 đỏ không merge + ảnh, audit đủ `blocked`, `override-promoted` (`INC-2601`), `rolled-back` về v2 (4.16s), phân tích đúng nguyên nhân `logix-pro` kèm diff, 2 check relative hỏng, 2 trace Public + ảnh, và trả lời đúng câu hỏi ngưỡng tuyệt đối.
  - **C6 — Báo cáo & nộp bài (10/10):** Đúng tên repo, đúng tên file báo cáo, đủ file JSON không sửa tay, không commit `.env`/key, toàn bộ 10 link trace mở công khai được. *(Lưu ý nhỏ: mục Email đang để placeholder `<email-hoc-vien>` để tránh lộ PII; cần nộp link repo lên LMS trước deadline).*
  - **Bonus (10/10):** B1 (`canary.py` + 3 test có ý nghĩa trong `tests/test_my_canary.py` + phân tích sticky routing: 5/5); B2 (`drift.py` + `b2-drift.txt` + `eval-v2-peak.json` + phân tích PSI = 0.6883 & ngưỡng cảnh báo: 5/5).
  - **Tổng tự chấm:** **100/100 điểm chính + 10/10 điểm bonus**.
- Điều học được nhiều nhất: gate phải *fail-closed* (INCONCLUSIVE không phải PASS), ngưỡng relative bắt được regression mà ngưỡng tuyệt đối bỏ lọt (hotfix vẫn đạt json_valid/tool_error nhưng cost ×16.7), và rollback bằng dời nhãn một version bất biến nhanh và an toàn hơn rollback code.

## 10. Tài liệu tham khảo

- Tài liệu đã dùng: đề bài và slide của lab (§2 release unit, §3 eval gate/rollback), `RUBRIC.md`, `RULES.md`, tài liệu Langfuse (trace/tag/metadata/score) và Google ADK.
- Công cụ AI đã dùng: Antigravity (agent swarm `/team`: một auditor và hai dev worker, mô hình Gemini và Claude) — dùng để cài đặt `bundle.py`, `gate.py`, `release.py`, test, `canary.py`, `drift.py`, chạy pipeline CP1–CP5 trên CLI, chụp PR bằng `agent-browser` và soạn báo cáo này. Mọi con số trong báo cáo đã được đối chiếu với report/audit/registry do CLI sinh ra.
