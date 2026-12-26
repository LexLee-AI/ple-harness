P1-58 canary 51942247255 replay fixture provenance
===================================================
Source trajectory:
  /home/user/Doubao/chats/38458675473057282/.canary_51942247255/artifacts/data-hall-mep-routing-offset/trajectory.json
  sha256 c64537fe3108b095b90abd0bc0ad2f973d65a886a6a6966f7622f3a8b9e08811
Source harness log:
  /home/user/Doubao/chats/38458675473057282/.canary_51942247255/logs/ple/runs/lex-ple-harness-20261226-114142/attempt1/jobs/dev/data-hall-mep-routing-offset__SFvjvAP/agent/lex-ple-harness.txt
  sha256 a9f6f3e0891b877fd217b9cebedc41864e0333fd48b2fc8690b822f9b9dd8a6d
trajectory_min.json keeps schema/session/final_metrics and every step's
step_id/source/tool_calls (observations removed to keep the fixture small).
session_replay.log keeps the model `harness:` tool lines and the helper-write
RPC lines immediately followed by PLE_HC_IN exec, truncated to 180/140 chars.
Expected replay metrics:
  total_steps=536, effective_model_tool_calls=46 (43 bash + 2 read + 1 write),
  helper model writes=0/0B, helper internal writes=3/315220B, skipped=0.
