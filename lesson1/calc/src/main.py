import math
import re
from dataclasses import field

import flet as ft


@ft.control
class CalcButton(ft.Button):
    expand: int = field(default_factory=lambda: 1)


@ft.control
class DigitButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.WHITE_24
    color: ft.Colors = ft.Colors.WHITE


@ft.control
class ActionButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.ORANGE
    color: ft.Colors = ft.Colors.WHITE


@ft.control
class ExtraActionButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.BLUE_GREY_100
    color: ft.Colors = ft.Colors.BLACK


@ft.control
class ScientificButton(CalcButton):
    bgcolor: ft.Colors = ft.Colors.WHITE_12
    color: ft.Colors = ft.Colors.WHITE


@ft.control
class CalculatorApp(ft.Container):
    def init(self):
        self.width = 460
        self.bgcolor = ft.Colors.BLACK
        self.border_radius = ft.BorderRadius.all(20)
        self.padding = 20

        # 上段：確定した数式を表示
        self.sub_display = ft.Text(
            value="",
            color=ft.Colors.WHITE_54,
            size=16,
        )
        # 下段：入力中の数式・計算結果を表示
        self.result = ft.Text(
            value="0",
            color=ft.Colors.WHITE,
            size=32,
        )
        self.clear_btn = ExtraActionButton(content="AC", on_click=self.button_clicked)
        self.reset_all()

        self.content = ft.Column(
            controls=[
                ft.Column(
                    spacing=2,
                    horizontal_alignment=ft.CrossAxisAlignment.END,
                    controls=[
                        ft.Row(
                            controls=[self.sub_display],
                            alignment=ft.MainAxisAlignment.END,
                        ),
                        ft.Row(
                            controls=[self.result],
                            alignment=ft.MainAxisAlignment.END,
                        ),
                    ],
                ),
                ft.Row(
                    controls=[
                        ScientificButton(content="sin", on_click=self.button_clicked),
                        self.clear_btn,
                        ExtraActionButton(content="+/-", on_click=self.button_clicked),
                        ExtraActionButton(content="%", on_click=self.button_clicked),
                        ActionButton(content="÷", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        ScientificButton(content="cos", on_click=self.button_clicked),
                        DigitButton(content="7", on_click=self.button_clicked),
                        DigitButton(content="8", on_click=self.button_clicked),
                        DigitButton(content="9", on_click=self.button_clicked),
                        ActionButton(content="×", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        ScientificButton(content="tan", on_click=self.button_clicked),
                        DigitButton(content="4", on_click=self.button_clicked),
                        DigitButton(content="5", on_click=self.button_clicked),
                        DigitButton(content="6", on_click=self.button_clicked),
                        ActionButton(content="-", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        ScientificButton(content="√", on_click=self.button_clicked),
                        DigitButton(content="1", on_click=self.button_clicked),
                        DigitButton(content="2", on_click=self.button_clicked),
                        DigitButton(content="3", on_click=self.button_clicked),
                        ActionButton(content="+", on_click=self.button_clicked),
                    ]
                ),
                ft.Row(
                    controls=[
                        ScientificButton(content="log", on_click=self.button_clicked),
                        DigitButton(
                            content="0", expand=2, on_click=self.button_clicked
                        ),
                        DigitButton(content=".", on_click=self.button_clicked),
                        ActionButton(content="=", on_click=self.button_clicked),
                    ]
                ),
            ]
        )

    def reset_all(self):
        self.expr = "0"
        self.just_evaluated = False
        self.sub_display.value = ""
        self.clear_btn.content = "AC"

    def button_clicked(self, e):
        data = e.control.content

        if self.expr == "Error":
            self.reset_all()
            if data in ("AC", "C"):
                self.sync_display()
                return

        # AC / C（1文字消去）
        if data in ("AC", "C"):
            if data == "C" and not self.just_evaluated:
                self.backspace()
            else:
                self.reset_all()
            self.sync_display()
            return

        # 数字（0〜9）
        if data in ("0", "1", "2", "3", "4", "5", "6", "7", "8", "9"):
            if self.just_evaluated or self.expr == "0":
                self.expr = data
                self.sub_display.value = ""
                self.just_evaluated = False
            else:
                # 閉じ括弧の直後に数字を押したら "×" を補う（例: sin(6) の後に 2 -> sin(6)×2）
                if self.expr.endswith(")"):
                    self.expr += "×" + data
                # 直前の数値部分が "0" 単独なら置き換え
                elif re.search(r"(^|[+\-×÷(])0$", self.expr):
                    self.expr = self.expr[:-1] + data
                else:
                    self.expr += data
            self.clear_btn.content = "C"

        # 小数点（.）
        elif data == ".":
            if self.just_evaluated:
                self.expr = "0."
                self.sub_display.value = ""
                self.just_evaluated = False
            else:
                if self.expr.endswith(")"):
                    self.expr += "×0."
                else:
                    last_num = re.split(r"[+\-×÷(]", self.expr)[-1]
                    if "." in last_num:
                        return
                    if not last_num:
                        self.expr += "0."
                    else:
                        self.expr += "."
            self.clear_btn.content = "C"

        # 四則演算子（+ - × ÷）
        elif data in ("+", "-", "×", "÷"):
            if self.just_evaluated:
                self.sub_display.value = ""
                self.just_evaluated = False
            # 未閉じの括弧があれば自動で閉じてから演算子をつける（例: sin(6 -> sin(6)+）
            self.expr = self.auto_close_parens(self.expr)
            if self.expr[-1] in ("+", "-", "×", "÷"):
                self.expr = self.expr[:-1] + data
            else:
                self.expr += data
            self.clear_btn.content = "C"

        # 科学計算ボタン（sin, cos, tan, √, log）
        # ・「sin」→「6」と押した場合：sin(6  （演算子や = を押すと sin(6) になる）
        # ・「6」→「sin」と押した場合：sin(6)
        elif data in ("sin", "cos", "tan", "√", "log"):
            if self.just_evaluated:
                # 直前の計算結果（例: 6）を sin(6) に変換
                self.expr = f"{data}({self.expr})"
                self.sub_display.value = ""
                self.just_evaluated = False
            elif self.expr == "0":
                # 初期状態から押した場合は sin( を入力
                self.expr = f"{data}("
            else:
                # 末尾に既存の関数式（例: cos(6)）または数値（例: 6）があれば括弧で包む
                func_match = re.search(r"((?:sin|cos|tan|log|√)\([^()]*\))$", self.expr)
                num_match = re.search(r"(\d+\.?\d*)$", self.expr)
                if func_match:
                    start = func_match.start(1)
                    self.expr = f"{self.expr[:start]}{data}({func_match.group(1)})"
                elif num_match:
                    start = num_match.start(1)
                    self.expr = f"{self.expr[:start]}{data}({num_match.group(1)})"
                else:
                    # 末尾が演算子や "(" の後ろならそのまま追加（例: 10+ -> 10+√(）
                    self.expr += f"{data}("
            self.clear_btn.content = "C"

        # 符号反転（+/-）
        elif data == "+/-":
            if self.expr == "0":
                return
            match = re.search(r"(-?)((?:sin|cos|tan|log|√)\([^()]*\)|\d+\.?\d*)$", self.expr)
            if match:
                sign, term = match.group(1), match.group(2)
                start = match.start(1)
                if sign == "-":
                    need_plus = start > 0 and (self.expr[start - 1].isdigit() or self.expr[start - 1] == ")")
                    self.expr = self.expr[:start] + ("+" if need_plus else "") + term
                else:
                    self.expr = self.expr[:start] + "-" + term
                self.just_evaluated = False

        # パーセント（%）
        elif data == "%":
            match = re.search(r"(\d+\.?\d*)$", self.expr)
            if match:
                val = float(match.group(1)) / 100
                self.expr = self.expr[: match.start(1)] + self.format_number(val)
                self.just_evaluated = False

        # イコール（=）
        elif data == "=":
            if self.just_evaluated:
                return
            formula = self.auto_close_parens(self.expr)
            if formula[-1] in ("+", "-", "×", "÷"):
                formula = formula[:-1]
            res = self.evaluate_expression(formula)
            self.sub_display.value = f"{formula} ="
            self.expr = res
            self.just_evaluated = True
            self.clear_btn.content = "AC"

        self.sync_display()

    def auto_close_parens(self, expr):
        open_count = expr.count("(") - expr.count(")")
        if open_count > 0:
            if expr.endswith("("):
                expr += "0"
            expr += ")" * open_count
        return expr

    def backspace(self):
        # 末尾が sin( / cos( / tan( / log( / √( の場合はまとめて消す
        match = re.search(r"(sin\(|cos\(|tan\(|log\(|√\()$", self.expr)
        if match:
            self.expr = self.expr[: match.start()]
        else:
            self.expr = self.expr[:-1]

        if not self.expr or self.expr == "-":
            self.expr = "0"
            self.clear_btn.content = "AC"

    def evaluate_expression(self, expr):
        try:
            tokens = re.findall(r"sin|cos|tan|log|√|\d+\.\d+|\d+|[+\-×÷()]", expr)
            if not tokens:
                return "0"

            pos = 0

            def parse_expr():
                nonlocal pos
                val = parse_term()
                while pos < len(tokens) and tokens[pos] in ("+", "-"):
                    op = tokens[pos]
                    pos += 1
                    right = parse_term()
                    val = val + right if op == "+" else val - right
                return val

            def parse_term():
                nonlocal pos
                val = parse_unary()
                while pos < len(tokens) and tokens[pos] in ("×", "÷"):
                    op = tokens[pos]
                    pos += 1
                    right = parse_unary()
                    if op == "÷":
                        if right == 0:
                            raise ZeroDivisionError
                        val = val / right
                    else:
                        val = val * right
                return val

            def parse_unary():
                nonlocal pos
                if pos >= len(tokens):
                    raise ValueError("Incomplete expression")
                tok = tokens[pos]
                if tok == "+":
                    pos += 1
                    return parse_unary()
                if tok == "-":
                    pos += 1
                    return -parse_unary()
                if tok in ("sin", "cos", "tan", "√", "log"):
                    pos += 1
                    arg = parse_primary()
                    if tok == "sin":
                        return math.sin(arg)
                    elif tok == "cos":
                        return math.cos(arg)
                    elif tok == "tan":
                        return math.tan(arg)
                    elif tok == "√":
                        if arg < 0:
                            raise ValueError("Negative sqrt")
                        return math.sqrt(arg)
                    elif tok == "log":
                        if arg <= 0:
                            raise ValueError("Non-positive log")
                        return math.log10(arg)
                return parse_primary()

            def parse_primary():
                nonlocal pos
                if pos >= len(tokens):
                    raise ValueError("Unexpected end")
                tok = tokens[pos]
                if tok == "(":
                    pos += 1
                    val = parse_expr()
                    if pos >= len(tokens) or tokens[pos] != ")":
                        raise ValueError("Missing closing parenthesis")
                    pos += 1
                    return val
                if re.match(r"^\d+(\.\d+)?$", tok):
                    pos += 1
                    return float(tok)
                raise ValueError(f"Unexpected token: {tok}")

            result = parse_expr()
            if pos != len(tokens) or math.isnan(result) or math.isinf(result):
                return "Error"
            return self.format_number(result)
        except Exception:
            return "Error"

    def format_number(self, num):
        if isinstance(num, str):
            return num
        if abs(num) < 1e-12:
            return "0"
        if num % 1 == 0:
            return str(int(num))
        return str(round(num, 8))

    def sync_display(self):
        self.result.value = self.expr
        self.update()


def main(page: ft.Page):
    page.title = "科学計算電卓"
    calc = CalculatorApp()
    page.add(calc)


if __name__ == "__main__":
    ft.run(main)