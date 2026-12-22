# Hands UIA Driver (v0.2)

Real Windows driver behind the Hands interface.

## Install (Windows)
```powershell
pip install -r src/hands-mcp/requirements-windows.txt
```

## Observe
```python
from uia_driver import WindowsUIADriver
import server
driver = WindowsUIADriver()
print(server.call("screenshot", driver=driver))
print(driver.uia_tree(depth=2))
```

## Act, ask-first
```python
# Blocked without approval:
print(server.call("click", {"title": "Save"}, driver=driver))
# Approved:
print(server.call("click", {"title": "Save"}, approved=True, driver=driver))
```

## Verify
```python
before = driver.screenshot_hash()
# act...
print(server.call("verify", {"before_hash": before}, driver=driver))
```

## Safety
Delete, send, spend, login, registry, and shutdown do not exist as tools.
Screenshot bytes stay local unless the owner explicitly stores or shares
them. Preserve desktop state and icons. Auto mode only inside a named scope.
