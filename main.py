from decimal import Decimal, DecimalException, localcontext

import flet as ft


class Calculator:
    def __init__(self):
        self.clear()

    def clear(self):
        self.display = "0"
        self.left = None
        self.operator = None
        self.new_entry = True

    @staticmethod
    def calculate(left, right, operator):
        with localcontext() as context:
            context.prec = 12
            if operator == "+":
                return left + right
            if operator == "−":
                return left - right
            if operator == "×":
                return left * right
            return left / right

    @staticmethod
    def format_number(value):
        if not value:
            return "0"
        value = value.normalize()
        if -8 <= value.adjusted() <= 11:
            return format(value, "f")
        return format(value, "E")

    def press(self, key):
        if key == "AC":
            self.clear()
            return

        if self.display == "Error":
            self.clear()

        if key in "0123456789.":
            if self.new_entry or "E" in self.display:
                self.display = "0"
                self.new_entry = False
            if key == ".":
                if "." not in self.display:
                    self.display += "."
            elif self.display == "0":
                self.display = key
            elif len(self.display) < 15:
                self.display += key
            return

        # 入力中の数字を右から1文字だけ消す。
        if key == "⌫":
            if not self.new_entry and "E" not in self.display:
                shortened = self.display[:-1]
                self.display = shortened if shortened not in ("", "-") else "0"
            return

        try:
            if key in ("±", "%"):
                value = Decimal(self.display)
                if key == "±":
                    value = -value
                else:
                    value /= 100
                self.display = self.format_number(value)
                # % や ± を押した値を、次の演算に使えるようにする。
                self.new_entry = self.operator is None
                return

            if self.operator and not self.new_entry:
                result = self.calculate(
                    self.left, Decimal(self.display), self.operator
                )
                self.display = self.format_number(result)

            if key == "=":
                self.left = None
                self.operator = None
            else:
                self.left = Decimal(self.display)
                self.operator = key
            self.new_entry = True
        except DecimalException:
            self.clear()
            self.display = "Error"


def main(page: ft.Page):
    page.title = "電卓"
    page.bgcolor = "#EAF1F0"
    page.padding = 12
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.scroll = ft.ScrollMode.AUTO

    calculator = Calculator()
    display = ft.Text(
        calculator.display,
        color="#F2FAF8",
        size=32,
        text_align=ft.TextAlign.RIGHT,
        max_lines=1,
        expand=True,
    )

    def button_clicked(event):
        calculator.press(event.control.data)
        display.value = calculator.display
        display.size = 25 if len(display.value) > 13 else 32
        page.update()

    def make_button(label):
        background, foreground = "#FFFFFF", "#17343B"
        if label in ("AC", "±", "%", "⌫"):
            background = "#D8EAE6"
        if label in ("÷", "×", "−", "+", "="):
            background, foreground = "#14645D", "#FFFFFF"
        return ft.Button(
            content=label,
            data=label,
            on_click=button_clicked,
            bgcolor=background,
            color=foreground,
            height=49,
            expand=1,
        )

    keypad = [
        ("AC", "±", "%", "÷"),
        ("7", "8", "9", "×"),
        ("4", "5", "6", "−"),
        ("1", "2", "3", "+"),
        ("⌫", "0", ".", "="),
    ]
    page.add(
        ft.Container(
            width=360,
            bgcolor="#F7FBFA",
            padding=16,
            border_radius=ft.BorderRadius.all(20),
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Text("電卓", size=19, color="#17343B"),
                    ft.Container(
                        padding=16,
                        bgcolor="#183840",
                        border_radius=ft.BorderRadius.all(12),
                        content=ft.Row(controls=[display]),
                    ),
                    *[
                        ft.Row(
                            controls=[make_button(label) for label in row],
                            spacing=8,
                        )
                        for row in keypad
                    ],
                ],
            ),
        )
    )


if __name__ == "__main__":
    ft.run(main)
