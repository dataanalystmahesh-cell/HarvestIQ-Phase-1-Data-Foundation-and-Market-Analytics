# Decision log, HarvestIQ Release 1.0

Source: replies from Ms. Sravani Koneru in the Team Workspace.

| No. | Topic | Decision | Type | Gap or note |
|---|---|---|---|---|
| D1 | Opening stock | Record stock at 1 December 2025 as opening stock, using details found in the files. | Client instruction | Client cannot provide more. Rate and storage unknown. |
| D2 | Opening stock | Record only stock shown in the files; the files show none. | Open question | At least 14,088 qtl of stored sales have no matching purchase. |
| D3 | Opening stock cost | Leave cost blank and keep it outside the holding result. | Assumption, not a decision | No rate available. |
| D4 | Lots | CS-2 is a storage. Each stored purchase is one lot; oldest stock is used first. | Confirmed | No lot register. |
| D5 | Y in COLD_STORAGE | Y means Yard. These rows are not stored. | Confirmed | 1,402 rows. |
| D6 | Storage remarks | Blank storage with "CS lot" or "cold storage" remarks counts as stored. | Client assumption | Storage name unknown. |
| D7 | Amount mismatch | Use quantity x rate. Keep the file amount for tracing. | Client assumption | Commission and deductions undecided. |
| D8 | Five one-bag entries with odd names | Treat as ordinary entries. | Client instruction, not decided | Whether they are test entries (GC10781, GC11665, GC12660 and two others). |
| D9 | Byadgi type and Kaddi | Byadgi type is counted with 341 and Kaddi with 334. | Client assumption | Not decided. |
| D10 | Other variety names | Teja, TEJA, S17, Teja (S17) = Teja; 334, S4, Sannam, Sannam 334 = 334; 341, 341 Byadgi = 341. | Confirmed | None |
| D11 | Grades | Best, A, Super, Fancy = Best; Medium, B, Avg = Medium; Tallu, Seconds, C, Discoloured = Tallu. | Confirmed | None |
| D12 | Party identity | Go by party code. | Client assumption | Some codes have different names. |
| D13 | Rows without a party code | Give each a temporary code; do not merge by name. | Assumption, not a decision | 178 rows. |
| D14 | Empty STALK | Treat as without stalk (stemless): compare with market price plus 8%. | Client assumption | 890 rows. Not decided. |
| D15 | Empty PAY_DATE | Treat as unpaid. | Client assumption | 342 rows. Not decided. |
| D16 | Payment 3 days before the deal | Treat as advances. | Client assumption | 48 rows. |
| D17 | Price for 341 and Byadgi type | Use Guntur "Byadgi" where published, otherwise "Other". Flag which was used. | Confirmed | None |
| D18 | Price for Kaddi | Counted with 334, so use the 334 price. | Confirmed | Follows D9. |
| D19 | Tallu price | Compare with the minimum price. | Confirmed | None |
| D20 | Masala company buyers | Identify from buyer names in the party list; show only party codes in outputs. | Client assumption (code-only outputs: BRD rule) | Method not decided. |
| D21 | Impossible payment dates | Treat as unpaid. Keep the original value for tracing. | Client assumption | GC10664, GC10684, GC10714, GC10845. |
| D22 | Farm-gate and blank MARKET | Compare with the Guntur yard price. | Client assumption | 1,159 rows with no market. |
| D23 | No public price on a day | Use the previous trading day's price and mark the row. | Client assumption | Count the marked rows. |
| D24 | Markets | Guntur APMC only. | Confirmed | None |
| D25 | Cold storage rent | Charge Rs 180 per bag in full for any part of a season. | Client assumption | Season dates not given. |
| D26 | Rent after 9 months | Charge one season's rent of Rs 180 per bag only and flag the lot. The further Rs 180 is removed. | Open assumption | Not decided by the client. |
| D27 | Part months and weight loss | Count part months by days. Weight loss is 1% of original weight per month. | Client assumption | Not decided. |
| D28 | Interest period | Starts at payment and stops at receipt. | Client assumption | Missing dates: see D29. |
| D29 | Interest with missing dates | Unpaid purchase: no interest, flagged. Sale money not received: run to 30 November 2026, flagged. | Accepted by client | Show how many lots are affected. |
| D30 | Gross margin | Use the buying price of the sale month, by variety, not split by grade. No purchase that month: leave margin blank and list it. | Client assumption | Not decided. |
| D31 | Unsold stock | Value at the latest Agmarknet Guntur price for the same variety and grade; mark the rows. | Client assumption | Not decided. |
| D32 | Daily purchase register | No format available. Work from the stock sheet and ledger files. | Gap | Format missing. |
| D33 | Stock sheet | "Rate paid" is per quintal; balance allows for weight loss. | Client assumption | No filled sample. |
| D34 | The two reports | For reference only; not built into the dashboard unless the design needs it. | Confirmed | None |
| D35 | Matching sales to lots | Only sales marked as stored are matched to lots. Rows without the stored mark are not stored. | Confirmed | Unmatched sales are listed under D2. |
| D36 | Price source | Guntur APMC only. Where CEDA and Agmarknet differ for Guntur, use Agmarknet. | Confirmed | Count the days that differ. |
| D37 | Seven rows marked test | Keep them in, flagged, until the client decides. | Open assumption | BRD R4 asks for test rows to be set aside. Stored opening stock is now 14,088 qtl, non-stored shortfall 22,735 qtl; 145 rows have amount mismatches; 892 have blank STALK. |
| D38 | Lots without lot numbers or storage name | Sales that name a storage take the oldest lot of that variety in that storage. Sales with no storage name take the oldest lot of that variety in any storage, including lots with no storage name, which are shown as storage not recorded. | Client instruction; the no-name case is an open assumption | No lot codes in the files. |
| D39 | Design approval | Client approved the design in writing in the Team Workspace, on the basis of the written summary (she could not open the full document). Build only the first slice for now. | Confirmed | Open questions stay open: D2, D26. Assumptions: D3, D13. |
| D40 | Teja and 334 price names | Compare both with the Guntur red varieties together (Guntur, Red, Red New, Red Top). 341: Byadgi where published, otherwise Other. | Open assumption | Not decided by the client. 341 has no March price. |
| D41 | March 2026 price source | data.gov.in variety-wise daily prices, downloaded 26 December 2026: 65 rows, 17 trading days. | Record | No arrivals in this file; get them from Agmarknet. 14 calendar days have no price. |
| D42 | 341 rows with no March price | Show them as "no price"; do not substitute another variety unless the client says so. | Open question (client instruction) | 115 rows of 341 in March 2026; neither Byadgi nor Other is in the price file. |
| D43 | Test server | Run the first slice locally on a team computer with "streamlit run app.py", at http://localhost:8501. Hosting for the test server is not decided. | Open question (client instruction) | No server from the client. Day 10 test server milestone is not met. Ask the project coordinator where to host; no client data goes to a public service. |
| D44 | Change request: unsold cold storage lots page | Approved for this release: each unsold lot's value at the latest published Guntur price, after rent, weight loss and interest, with the price date shown. Lines with and without interest (D45). About 3 team days including lot matching. R15 moves to the next release. | Confirmed (Ms. Sravani Koneru, 31 December 2026) | Open assumptions D26, D38 and D40 still apply. |
| D45 | Interest in holding cost | Interest stays in the holding cost. Show two lines: with interest and without interest. | Confirmed (Ms. Sravani Koneru, 31 December 2026) | Reason: the firm draws a cash credit limit from February to April, so interest is a real cost in the peak months, even though part of the money is the firm's own. Raised by the Senior Partner, who asked to exclude it. |
