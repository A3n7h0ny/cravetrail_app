import flet as ft
import httpx

API_BASE_URL = "http://127.0.0.1:8000"
CATEGORIES = ["All", "Street Food", "Coffee", "Markets", "Saved"]

CATEGORY_STYLE = {
    "Street Food": (ft.Icons.LUNCH_DINING_ROUNDED, ft.Colors.DEEP_ORANGE_600, ft.Colors.DEEP_ORANGE_50),
    "Coffee": (ft.Icons.COFFEE_ROUNDED, ft.Colors.BROWN_700, ft.Colors.AMBER_50),
    "Markets": (ft.Icons.STOREFRONT_ROUNDED, ft.Colors.TEAL_700, ft.Colors.TEAL_50),
}


def style_for(category: str) -> tuple:
    return CATEGORY_STYLE.get(
        category,
        (ft.Icons.PLACE_ROUNDED, ft.Colors.INDIGO_700, ft.Colors.INDIGO_50),
    )


async def api_get_spots(
    category: str | None = None,
    saved_only: bool = False,
    query: str = "",
) -> list[dict]:
    params: dict[str, str | bool] = {}
    if category:
        params["category"] = category
    if saved_only:
        params["saved"] = True
    if query.strip():
        params["q"] = query.strip()
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.get(f"{API_BASE_URL}/spots", params=params)
        resp.raise_for_status()
        return resp.json()


async def api_create_spot(payload: dict) -> dict:
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.post(f"{API_BASE_URL}/spots", json=payload)
        resp.raise_for_status()
        return resp.json()


async def api_toggle_save(spot: dict) -> dict:
    method = "DELETE" if spot["saved"] else "POST"
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.request(method, f"{API_BASE_URL}/spots/{spot['id']}/save")
        resp.raise_for_status()
        return resp.json()


async def api_toggle_visited(spot: dict) -> dict:
    async with httpx.AsyncClient(timeout=8.0) as client:
        resp = await client.post(f"{API_BASE_URL}/spots/{spot['id']}/visited")
        resp.raise_for_status()
        return resp.json()


def main(page: ft.Page) -> None:
    page.title = "CraveTrail · Street Food & Coffee Passport"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F7F4EF"
    page.window.width = 460
    page.window.height = 760

    state: dict = {"active_category": "All", "search": ""}

    def set_view(control: ft.Control) -> None:
        page.controls.clear()
        page.add(control)
        page.update()

    def open_add_spot_dialog(e: ft.ControlEvent) -> None:
        name_field = ft.TextField(label="Spot Name", hint_text="e.g. Sunset Brew Co.")
        category_dd = ft.Dropdown(
            label="Category",
            value="Street Food",
            options=[
                ft.dropdown.Option("Street Food"),
                ft.dropdown.Option("Coffee"),
                ft.dropdown.Option("Markets"),
            ],
        )
        area_field = ft.TextField(label="Neighborhood", hint_text="e.g. Hatfield")
        price_field = ft.TextField(label="Price Range", value="R50 - R85")
        vibe_field = ft.TextField(label="Vibe Tag", value="Hidden Gem")
        notes_field = ft.TextField(
            label="Tasting Notes",
            hint_text="What makes it special?",
            multiline=True,
            min_lines=2,
            max_lines=3,
        )
        error_lbl = ft.Text("", color=ft.Colors.RED_700, size=12, visible=False)

        def close_dlg(_ev=None):
            dialog.open = False
            page.update()

        async def submit_spot(_ev):
            if not name_field.value or not name_field.value.strip() or not area_field.value or not area_field.value.strip():
                error_lbl.value = "Please enter both a spot name and neighborhood."
                error_lbl.visible = True
                page.update()
                return

            payload = {
                "name": name_field.value.strip(),
                "category": category_dd.value or "Street Food",
                "neighborhood": area_field.value.strip(),
                "price_range": (price_field.value or "R50 - R85").strip(),
                "rating": 4.7,
                "vibe": (vibe_field.value or "Local Gem").strip(),
                "notes": (notes_field.value or "Added to your passport.").strip(),
            }
            try:
                await api_create_spot(payload)
                dialog.open = False
                page.update()
                await show_spots(state["active_category"])
            except Exception as ex:
                error_lbl.value = f"Could not save spot: {ex}"
                error_lbl.visible = True
                page.update()

        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Add New Spot", weight=ft.FontWeight.BOLD),
            content=ft.Column(
                controls=[
                    name_field,
                    category_dd,
                    area_field,
                    price_field,
                    vibe_field,
                    notes_field,
                    error_lbl,
                ],
                spacing=10,
                tight=True,
                width=360,
            ),
            actions=[
                ft.TextButton("Cancel", on_click=close_dlg),
                ft.Button(
                    content="Add Spot",
                    bgcolor="#1E3A2F",
                    color=ft.Colors.WHITE,
                    on_click=lambda ev: page.run_task(submit_spot, ev),
                ),
            ],
        )
        page.overlay.append(dialog)
        dialog.open = True
        page.update()

    def build_detail_view(spot: dict) -> ft.Control:
        icon, color, tint = style_for(spot["category"])
        save_btn = ft.IconButton(
            icon=ft.Icons.BOOKMARK_ROUNDED if spot["saved"] else ft.Icons.BOOKMARK_BORDER_ROUNDED,
            icon_color="#1E3A2F" if spot["saved"] else ft.Colors.GREY_600,
            tooltip="Saved",
        )
        visited_chip = ft.Chip(
            label=ft.Text("Visited" if spot.get("visited") else "Mark Visited"),
            leading=ft.Icon(
                ft.Icons.CHECK_CIRCLE_ROUNDED if spot.get("visited") else ft.Icons.RADIO_BUTTON_UNCHECKED,
                size=16,
                color="#1E3A2F" if spot.get("visited") else ft.Colors.GREY_600,
            ),
            selected=bool(spot.get("visited")),
        )

        async def toggle_save_detail(_e):
            save_btn.disabled = True
            page.update()
            try:
                updated = await api_toggle_save(spot)
                spot["saved"] = updated["saved"]
                save_btn.icon = ft.Icons.BOOKMARK_ROUNDED if spot["saved"] else ft.Icons.BOOKMARK_BORDER_ROUNDED
                save_btn.icon_color = "#1E3A2F" if spot["saved"] else ft.Colors.GREY_600
            finally:
                save_btn.disabled = False
                page.update()

        async def toggle_visited_detail(_e):
            updated = await api_toggle_visited(spot)
            spot["visited"] = updated["visited"]
            visited_chip.selected = bool(spot["visited"])
            visited_chip.label = ft.Text("Visited" if spot["visited"] else "Mark Visited")
            visited_chip.leading = ft.Icon(
                ft.Icons.CHECK_CIRCLE_ROUNDED if spot["visited"] else ft.Icons.RADIO_BUTTON_UNCHECKED,
                size=16,
                color="#1E3A2F" if spot["visited"] else ft.Colors.GREY_600,
            )
            page.update()

        save_btn.on_click = lambda e: page.run_task(toggle_save_detail, e)
        visited_chip.on_select = lambda e: page.run_task(toggle_visited_detail, e)

        return ft.Container(
            expand=True,
            padding=18,
            content=ft.Column(
                controls=[
                    ft.Row(
                        controls=[
                            ft.IconButton(
                                icon=ft.Icons.ARROW_BACK_ROUNDED,
                                on_click=lambda e: page.run_task(show_spots, state["active_category"]),
                            ),
                            ft.Text("Spot Details", size=16, weight=ft.FontWeight.W_600),
                            ft.Container(expand=True),
                            save_btn,
                        ]
                    ),
                    ft.Container(
                        padding=20,
                        border_radius=18,
                        bgcolor=tint,
                        content=ft.Column(
                            controls=[
                                ft.Row(
                                    controls=[
                                        ft.Container(
                                            padding=12,
                                            border_radius=14,
                                            bgcolor=ft.Colors.WHITE,
                                            content=ft.Icon(icon, color=color, size=32),
                                        ),
                                        ft.Column(
                                            controls=[
                                                ft.Text(
                                                    f"{spot['category']}  ·  ★ {spot.get('rating', 4.5)}",
                                                    size=12,
                                                    weight=ft.FontWeight.BOLD,
                                                    color=color,
                                                ),
                                                ft.Text(spot["name"], size=22, weight=ft.FontWeight.BOLD, color="#18181B"),
                                                ft.Text(spot["vibe"], size=12, color=ft.Colors.GREY_700),
                                            ],
                                            spacing=2,
                                            expand=True,
                                        ),
                                    ],
                                    spacing=14,
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                ),
                            ]
                        ),
                    ),
                    ft.Row(
                        controls=[
                            ft.Icon(ft.Icons.LOCATION_ON_ROUNDED, size=16, color=color),
                            ft.Text(spot["neighborhood"], size=13, weight=ft.FontWeight.W_500),
                            ft.Text("•", color=ft.Colors.GREY_400),
                            ft.Icon(ft.Icons.PAYMENTS_ROUNDED, size=16, color=color),
                            ft.Text(spot["price_range"], size=13, weight=ft.FontWeight.W_500),
                            ft.Container(expand=True),
                            visited_chip,
                        ],
                        spacing=6,
                    ),
                    ft.Divider(height=12),
                    ft.Text("Tasting Notes", size=15, weight=ft.FontWeight.BOLD, color="#18181B"),
                    ft.Container(
                        padding=16,
                        border_radius=14,
                        bgcolor=ft.Colors.WHITE,
                        content=ft.Text(spot["notes"], size=14, color=ft.Colors.GREY_800),
                    ),
                ],
                spacing=12,
                scroll=ft.ScrollMode.AUTO,
                expand=True,
            ),
        )

    def build_spot_card(spot: dict) -> ft.Control:
        icon, color, tint = style_for(spot["category"])
        save_btn = ft.IconButton(
            icon=ft.Icons.BOOKMARK_ROUNDED if spot["saved"] else ft.Icons.BOOKMARK_BORDER_ROUNDED,
            icon_color="#1E3A2F" if spot["saved"] else ft.Colors.GREY_500,
        )

        async def toggle_save_card(_e):
            save_btn.disabled = True
            page.update()
            try:
                updated = await api_toggle_save(spot)
                spot["saved"] = updated["saved"]
                save_btn.icon = ft.Icons.BOOKMARK_ROUNDED if spot["saved"] else ft.Icons.BOOKMARK_BORDER_ROUNDED
                save_btn.icon_color = "#1E3A2F" if spot["saved"] else ft.Colors.GREY_500
            finally:
                save_btn.disabled = False
                page.update()
            if state["active_category"] == "Saved" and not spot["saved"]:
                await show_spots("Saved")

        save_btn.on_click = lambda e: page.run_task(toggle_save_card, e)

        badges = [
            ft.Container(
                padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                border_radius=8,
                bgcolor=tint,
                content=ft.Text(spot["vibe"], size=11, weight=ft.FontWeight.W_600, color=color),
            ),
            ft.Text(f"★ {spot.get('rating', 4.5)}", size=12, weight=ft.FontWeight.BOLD, color="#B45309"),
        ]
        if spot.get("visited"):
            badges.append(
                ft.Container(
                    padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                    border_radius=8,
                    bgcolor="#E6F4EA",
                    content=ft.Text("Visited", size=11, weight=ft.FontWeight.W_600, color="#1E3A2F"),
                )
            )

        return ft.Card(
            elevation=1,
            bgcolor=ft.Colors.WHITE,
            shape=ft.RoundedRectangleBorder(radius=16),
            content=ft.Container(
                padding=14,
                border_radius=16,
                on_click=lambda e, s=spot: set_view(build_detail_view(s)),
                content=ft.Row(
                    controls=[
                        ft.Container(
                            width=50,
                            height=50,
                            border_radius=14,
                            bgcolor=tint,
                            alignment=ft.Alignment.CENTER,
                            content=ft.Icon(icon, color=color, size=26),
                        ),
                        ft.Column(
                            controls=[
                                ft.Text(spot["name"], size=16, weight=ft.FontWeight.BOLD, color="#18181B"),
                                ft.Text(
                                    f"{spot['neighborhood']} · {spot['price_range']}",
                                    size=12,
                                    color=ft.Colors.GREY_600,
                                ),
                                ft.Row(controls=badges, spacing=6, wrap=True),
                            ],
                            spacing=4,
                            expand=True,
                        ),
                        save_btn,
                    ],
                    spacing=12,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                ),
            ),
        )

    async def show_spots(category: str = "All") -> None:
        state["active_category"] = category

        hero_banner = ft.Container(
            padding=18,
            border_radius=20,
            bgcolor="#1E3A2F",
            content=ft.Row(
                controls=[
                    ft.Column(
                        controls=[
                            ft.Text("CRAVETRAIL PASSPORT", size=11, weight=ft.FontWeight.BOLD, color="#A7F3D0"),
                            ft.Text("Local Bites & Brews", size=22, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                            ft.Text(
                                "Curated street food, coffee stops & markets",
                                size=12,
                                color="#D1FAE5",
                            ),
                        ],
                        spacing=3,
                        expand=True,
                    ),
                    ft.IconButton(
                        icon=ft.Icons.ADD_LOCATION_ALT_ROUNDED,
                        icon_color=ft.Colors.WHITE,
                        bgcolor="#2D5445",
                        tooltip="Add a spot",
                        on_click=open_add_spot_dialog,
                    ),
                ],
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
        )

        async def on_search_change(e: ft.ControlEvent) -> None:
            state["search"] = e.control.value or ""
            await show_spots(state["active_category"])

        search_box = ft.TextField(
            value=state["search"],
            hint_text="Search name, neighborhood, or vibe...",
            prefix_icon=ft.Icons.SEARCH_ROUNDED,
            filled=True,
            fill_color=ft.Colors.WHITE,
            border_radius=14,
            border_color=ft.Colors.TRANSPARENT,
            on_submit=lambda e: page.run_task(on_search_change, e),
        )

        chips = ft.Row(
            controls=[
                ft.Chip(
                    label=ft.Text(cat),
                    selected=(cat == category),
                    selected_color="#D1FAE5",
                    on_select=lambda e, c=cat: page.run_task(show_spots, c),
                )
                for cat in CATEGORIES
            ],
            wrap=True,
            spacing=8,
            run_spacing=6,
        )

        list_area = ft.Container(
            expand=True,
            alignment=ft.Alignment.CENTER,
            content=ft.ProgressRing(color="#1E3A2F"),
        )

        set_view(
            ft.Container(
                expand=True,
                padding=ft.Padding(left=18, right=18, top=18, bottom=12),
                content=ft.Column(
                    controls=[hero_banner, search_box, chips, list_area],
                    spacing=12,
                    expand=True,
                ),
            )
        )

        try:
            filter_cat = None if category in ("All", "Saved") else category
            spots = await api_get_spots(
                category=filter_cat,
                saved_only=(category == "Saved"),
                query=state["search"],
            )
            if not spots:
                list_area.content = ft.Column(
                    controls=[
                        ft.Icon(ft.Icons.EXPLORE_OFF_ROUNDED, size=42, color=ft.Colors.GREY_400),
                        ft.Text("No matching spots found.", color=ft.Colors.GREY_600),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                )
            else:
                list_area.content = ft.ListView(
                    controls=[build_spot_card(s) for s in spots],
                    spacing=10,
                    expand=True,
                )
        except Exception as ex:
            list_area.content = ft.Container(
                padding=18,
                border_radius=14,
                bgcolor=ft.Colors.WHITE,
                content=ft.Column(
                    controls=[
                        ft.Text("Backend not running yet", size=15, weight=ft.FontWeight.BOLD),
                        ft.Text(
                            "Run: uvicorn backend.main:app --reload",
                            size=12,
                            color="#1E3A2F",
                            weight=ft.FontWeight.W_600,
                        ),
                        ft.Text(str(ex), size=11, color=ft.Colors.GREY_600),
                        ft.Button(
                            content="Retry",
                            on_click=lambda e: page.run_task(show_spots, category),
                        ),
                    ],
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=8,
                ),
            )
        page.update()

    page.run_task(show_spots, "All")


if __name__ == "__main__":
    ft.run(main)