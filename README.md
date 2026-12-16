# 缺課 Follow-up Agent（Prototype）

陳立教育 AI 職缺面試可展示的第一個 Prototype。用虛構範例資料，**不發送任何訊息**。

## 流程（對應職缺框架）

Trigger（點名出現缺課）→ Data（學生/班級/30 天缺課次數，聯絡方式只用遮罩）→
Reasoning（規則判斷優先級：第 3 次以上 high、需親自關懷）→
Action（產生家長訊息草稿 + 待辦佇列）→ Human Approval（行政核准/退回）→
Record（每次決策寫入 records.jsonl 稽核紀錄）

## 跑法

```bash
python3 followup_agent.py                 # 虛構範例：輸出依優先級排序的草稿佇列 + 指標
python3 followup_agent.py --approve FU-003  # 核准一筆（只改狀態+寫紀錄，不發送）
python3 test_followup_agent.py            # 測試
```

真實資料：`--csv` 匯入，欄位 student,branch,class_name,date,prior_absences_30d,guardian_contact_masked。

## 設計取捨（面試可講）

- **Human Approval 先行**：Agent 只寫草稿，人確認才送，第一線不會失控。
- **隱私**：聯絡方式遮罩、範例全虛構；真實學生資料不進外部免費 API。
- **可量測**：佇列輸出 decision_rate / high_priority，對應「缺課當日聯絡率、每件處理時間」先量 baseline。
- **下一步**：接點名系統匯出、家長回覆寫回、補課安排欄位；先進分校確認這是不是最痛的點再擴。
