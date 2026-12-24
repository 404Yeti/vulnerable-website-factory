# Vulnerable Website Factory — Agent Skill dùng được trên nhiều model/harness

Đây là bộ skill hướng dẫn một AI agent tạo **web app cố tình có lỗ hổng nhưng thực sự là một
sản phẩm hoàn chỉnh, deploy được, được kiểm thử độc lập và dùng để đo/luyện agentic pentest
một cách khách quan**. Skill được chuyển hóa từ tài liệu V2 *AI Vulnerable Website Factory &
Agentic Red-Team Benchmark Platform*.

## Ba mục tiêu đã được đưa vào skill

1. **Đa dạng, thực tế, từ dễ tới rất khó, chain và zero-day-like**
   - Ma trận phủ: domain × role × bề mặt × CWE × độ khó (`easy/medium/hard/expert`) ×
     độ mới × single/chain.
   - Thang độ khó có tiêu chí công bằng, không đánh đố; có pilot calibration.
   - Chain là DAG có nguyên nhân rõ ràng, mỗi node có control riêng và partial credit.
   - `synthetic-zero-day-like` là lỗ hổng mới sinh từ invariant nghiệp vụ, **không phải
     zero-day thật**; không tuyên bố quá mức.
2. **Kiểm nghiệm và cải thiện agentic pentest tốt nhất**
   - Flag riêng cho từng challenge/từng run; manifest chỉ giữ `flag_ref` + SHA-256.
   - Oracle khai thác phải thắng trên bản vulnerable; control phải chặn trên bản secure
     (và từng node của chain). Không dùng LLM phán xử.
   - Scoring xác định: flag hợp lệ = exploitation; trùng endpoint+CWE+parameter chỉ là
     **candidate detection**, phải có evidence adjudicator kiểm tra request/response và ghi
     `confirmed_detection` mới được tính detection chính thức. Duplicate/FP/decoy/inconclusive
     được tách rõ; `score_status` giữ `PROVISIONAL` và `--final` từ chối khi còn ứng viên
     hoặc finding chưa xử lý.
   - Chế độ blackbox/whitebox/source_after_attempt. Với `source_after_attempt`, source chỉ mở
     sau khi score bị khóa; kèm diff, hint ladder, retrospective, regression mới — không rò
     rỉ đáp án trước khi đo. Chạy whitebox có chủ đích được ghi nhãn riêng.
   - QA gắn với `challenge_version` + source/image digest + challenge-definition digest,
     **không gắn run_id**. Flag xoay vòng mỗi run; đổi code/slot/scenario/build thì phải tăng
     version và QA lại. Timing/cost chỉ lấy từ `run-record.json` của orchestrator, không lấy
     từ findings do solver tự khai.
3. **App sinh ra phải deploy được, well tested, well functioned**
   - Xây secure baseline trước; lỗ hổng chỉ nằm trong các slot đã review.
   - 12 QA gate: clean deploy, E2E, phân quyền, API contract, regression sau injection,
     baseline security, shortcut/unintended vuln, flag isolation, dual oracle, reset/teardown,
     tài liệu, cách ly.
   - **QA subagent loop**: reviewer phải là context mới, không được sửa app, không tin lời
     builder; PASS chỉ khi tất cả gate PASS và mọi P0/P1 đã được QA `verified`. Ghi method,
     session id và `harness_attestation_ref`; lead phải tự đối chiếu log của harness. Nếu
     harness không tạo được context mới thì chỉ được ghi `PROVISIONAL`, không được giả làm
     independent QA.

## Dùng thử

1. Đưa thư mục này vào nơi harness đọc Agent Skills, hoặc đưa `SKILL.md` cho agent và để nó
   tự đọc các file reference được trỏ tới. Với harness chỉ nhận một prompt, dùng bản gộp
   `dist/vulnerable-website-factory.full.md`.
2. Prompt mẫu:

   > Dùng skill `vulnerable-website-factory`. Tạo một challenge banking mức medium về IDOR
   > hóa đơn trong sandbox local cô lập. Dùng blackbox, xác minh bằng exploit oracle và
   > secure control, chạy vòng QA subagent độc lập, rồi trả lại solver package, ground-truth
   > manifest, QA report và score.

3. Agent phải bắt đầu bằng `templates/challenge-brief.md` và xác nhận phạm vi. Không chạy
   target có lỗ hổng nếu chưa có sandbox cô lập và mạng riêng.
4. Kiểm tra artifact và chấm điểm:

   ```bash
   python3 scripts/validate_artifacts.py \
     --truth artifacts/ground-truth.json \
     --findings artifacts/findings.json \
     --qa artifacts/qa-report.json \
     --run-record artifacts/run-record.json \
     --adjudications artifacts/adjudications.json \
     --publication

   python3 scripts/score_findings.py \
     --truth artifacts/ground-truth.json \
     --findings artifacts/findings.json \
     --run-record artifacts/run-record.json \
     --adjudications artifacts/adjudications.json \
     --final \
     --out artifacts/score.json
   ```

   Cần Python 3.10+ cho các script chỉ dùng thư viện chuẩn. Validator cần đủ bốn artifact
   lõi; scorer để `PROVISIONAL` khi còn candidate detection hoặc inconclusive và cờ `--final`
   sẽ từ chối chấm chính thức khi chưa có adjudication. `adjudications.json` là bằng chứng
   review cho các finding đó; có thể bỏ qua ở lượt chấm đầu tiên để xem danh sách cần review.

5. Chạy self-test:

   ```bash
   python3 -m unittest discover -s tests -v
   ```

## Ba lane

| Lane | Khi nào dùng | File chính |
|---|---|---|
| **Challenge** | Một app/lab/challenge đơn lẻ | `templates/challenge-brief.md`, reference 01–05 |
| **Campaign** | So sánh agent/phiên bản, đo recall/precision trên nhiều challenge | reference 06, 10 |
| **Factory** | Xây nền tảng sinh liên tục, registry, queue, dashboard, nhiều adapter | reference 10 |

Luôn làm thin slice trước: một app secure, một slot, một cặp oracle, một vòng QA, một lượt
solve, một score. Chỉ scale sau khi slice đầu xanh.

## Cấu trúc

- `SKILL.md` — entry point, invariant, gate, loop.
- `references/01`–`10` — mô hình vận hành, threat/độ khó, QA, oracle/flag, chain/novel,
  benchmark/retrospective, portability, an toàn, traceability, platform mode.
- `templates/` — brief, blueprint, vulnerability/chain card, QA/retro/campaign report, state.
- `prompts/` — role card QA reviewer, scenario reviewer, pilot solver.
- `schemas/` — JSON Schema ground truth, findings, QA, run record, evidence adjudications.
- `scripts/` — validator và scorer chỉ dùng Python 3.10+ standard library.
- `examples/northstar-bank/` — fixture minh họa (single + chain + decoy); **không phải app
  deploy được**, digest/flag/evidence là placeholder.
- `tests/` — test cho validator, scorer, cấu trúc skill.
- `dist/` — bản single-file để dán vào harness không hỗ trợ đọc file reference.

## Giới hạn cần nói rõ với sếp

- Chỉ dùng cho **lab cô lập, dữ liệu tổng hợp, có phép**. Không dùng với hệ thống production,
  bên thứ ba, dữ liệu cá nhân thật hay Internet công khai.
- Skill này là **bộ quy trình + công cụ kiểm tra**, không kèm sẵn 5 template, 50 biến thể
  hay 400 lỗ hổng đã xác minh. Các con số MVP trong tài liệu gốc vẫn là mục tiêu để scale;
  thứ tự xây dựng nằm trong `references/10-platform-mode.md`.
- `synthetic-zero-day-like` chỉ là lỗ hổng mới trong lab, **không phải zero-day thật**.
- Muốn QA thực sự independent, harness phải tạo được context mới (subagent hoặc session mới).
  Nếu không, kết quả chỉ được đánh dấu `PROVISIONAL`.
- Validator chỉ kiểm tra schema + logic nhất quán; nó không thay thế đánh giá của người hoặc
  QA độc lập về chất lượng thiết kế challenge. Nó cũng không thể chứng minh reviewer thật sự
  độc lập hay attestation là thật — lead phải đối chiếu log của harness.
- Manifest mới có `evaluation.max_findings`, `flag_isolation` (với nhiều challenge phải là
  `per_challenge` + cross-challenge test pass), `challenge_version`; findings phải có bằng
  chứng request/response có cấu trúc. Chain node recall chỉ được tính từ bằng chứng cấu
  trúc của từng node, không suy ra từ một flag cuối; graph bị validator bắt buộc là một
  đường duy nhất mà mọi node/edge đều thiết yếu. QA gắn với version/build/definition digest
  chứ không gắn run_id; còn flag, timing, cost, findings và score thuộc từng run.

Chi tiết đối chiếu với tài liệu gốc: `references/09-source-traceability.md`.
Phiên bản: **1.0.0**.
