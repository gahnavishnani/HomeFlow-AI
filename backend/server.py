from mcp.server.fastmcp import FastMCP

mcp = FastMCP("HomeFlow AI")

shopping_list = []

@mcp.tool()
def add_item(item: str) -> str:
    """Add an item to the household shopping list."""
    if item not in shopping_list:
        shopping_list.append(item)
        return f"Added {item} to your shopping list."
    return f"{item} is already in your shopping list."

@mcp.tool()
def get_shopping_list() -> list[str]:
    """Get all items in the household shopping list."""
    return shopping_list

@mcp.tool()
def remove_item(item: str) -> str:
    """Remove an item from the shopping list by matching its name."""
    item = item.strip().lower()
    for existing_item in shopping_list[:]:
        existing = existing_item.lower()
        if item == existing or item in existing:
            shopping_list.remove(existing_item)
            return f"Removed {existing_item} from your shopping list."
    return f"No shopping-list item matching '{item}' was found."

@mcp.tool()
def clear_items() -> str:
    """Remove every item from the household shopping list."""
    count = len(shopping_list)
    shopping_list.clear()
    return f"Cleared {count} item(s) from the shopping list."

if __name__ == "__main__":
    mcp.run(transport="streamable-http")
