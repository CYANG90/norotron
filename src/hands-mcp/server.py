"""Hands MCP stub: observe/act/verify with Ask-first safety.
Real implementations plug in UIA/screenshot/mouse/keyboard drivers.
This stub refuses destructive actions and never touches a screen."""
TOOLS=["screenshot","uia_tree","mouse_move","click","type_text","press_key","verify"]
BLOCKED={"delete","send","spend","login","registry","shutdown"}
def call(tool, args=None, approved=False, scope=None):
    if tool in BLOCKED: return {"ok":False,"error":"blocked tool"}
    if tool not in TOOLS: return {"ok":False,"error":"unknown tool"}
    if tool in ("click","type_text","press_key") and not approved and not scope:
        return {"ok":False,"error":"NEEDS_APPROVAL ask-first"}
    return {"ok":True,"tool":tool,"note":"stub: wire a real driver, then verify by read-back"}
if __name__=="__main__": print("hands-mcp stub tools:",TOOLS)
