"""Sway stores hidden windows on its special scratch workspace."""


def focused_workspace(node, workspace=None):
    if node.get("type") == "workspace":
        workspace = node.get("name")
    if node.get("focused") and workspace is not None and workspace != "__i3_scratch":
        return workspace
    for branch in ("nodes", "floating_nodes"):
        for child in node.get(branch, []):
            found = focused_workspace(child, workspace)
            if found is not None:
                return found


def workspace_of(node, wid, workspace=None):
    if node.get("type") == "workspace":
        workspace = node.get("name")
    if node.get("id") == wid:
        return workspace
    for branch in ("nodes", "floating_nodes"):
        for child in node.get(branch, []):
            found = workspace_of(child, wid, workspace)
            if found is not None:
                return found


def hidden(node, inside=False):
    inside = inside or (
        node.get("type") == "workspace" and node.get("name") == "__i3_scratch"
    )
    if inside and (node.get("window") or node.get("app_id")):
        yield node
    for branch in ("nodes", "floating_nodes"):
        for child in node.get(branch, []):
            yield from hidden(child, inside)


def focus_command(tree, wid):
    action = "scratchpad show" if any(w["id"] == wid for w in hidden(tree)) else "focus"
    return f"[con_id={int(wid)}] {action}"
