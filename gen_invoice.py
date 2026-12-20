#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Генерация PDF-счётов прототипа «Кабинет покупателя».

Два файла:
  assets/invoice.pdf       — предварительный счёт (9 подобранных позиций, 131 786 ₽)
  assets/invoice-final.pdf — итоговый счёт (10 позиций, 138 186 ₽)
"""
import os
import warnings
from fpdf import FPDF
from fpdf.enums import XPos, YPos

warnings.filterwarnings("ignore", category=DeprecationWarning)

BASE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(BASE, "assets")
FONT_DIR = "/usr/share/fonts/truetype/dejavu"

BRAND = (30, 64, 175)
INK = (15, 23, 42)
GRAY = (100, 116, 139)
LINE = (226, 232, 240)
ROWALT = (248, 250, 253)

SELLER = {
    "name": "ООО «ТехноСнаб Трейд»",
    "inn": "ИНН 7718450291, КПП 771801001",
    "addr": "115184, г. Москва, Озерковская наб., д. 12, стр. 2, эт. 4",
    "bank": "р/с 40702810100000031842 в ПАО «Альфа-Банк», БИК 044525593",
    "contacts": "тел. +7 (495) 640-22-10, zakaz@tehnosnab-trade.ru",
}

BUYER = {
    "name": "ООО «СтройАльянс»",
    "inn": "ИНН 7726451890, КПП 772601001",
    "addr": "115280, г. Москва, ул. Ленинская Слобода, д. 26, стр. 5, офис 412",
    "contact": "Контактное лицо: Петрова А. В., менеджер по закупкам, тел. +7 (495) 120-45-67 (доб. 215)",
    "bank": "р/с 40702810400000012345 в ПАО «Сбербанк», БИК 044525225, к/с 30101810400000000225",
}

ITEMS = [
    ("Кабель ВВГнг-LS 3×2,5 мм², НГ-LS, серия ТУ, барабан 100 м\n(в заявке: кабель ВВГнг-LS 3×2,5, бухта 100 м)", 8, "бухт", 4352),
    ("Профиль потолочный ПП 60×27 мм, оцинкованный, длина 3 м\n(в заявке: профиль потолочный ПП 60×27, 3 м)", 40, "шт", 385),
    ("Лист гипсокартонный влагостойкий ГКЛВ 12,5×1200×2500 мм\n(в заявке: гипсокартон влагостойкий 12,5 мм)", 24, "лист", 545),
    ("Саморез универсальный 3,5×25 мм, жёлтый цинк, 100 шт/уп\n(в заявке: саморез по дереву 3,5×25, уп. 100 шт)", 60, "уп", 214),
    ("Пена монтажная профессиональная 750 мл, пистолетная, зимняя\n(в заявке: пена монтажная 750 мл)", 36, "балл.", 425),
    ("Лента уплотнительная ПСУЛ 9×10 мм, рулон 20 м, самоклеящаяся\n(в заявке: уплотнитель самоклеющийся 9 мм, рулон 20 м)", 50, "рул", 178),
    ("Краска акриловая матовая белая, ведро 10 л, расход 8 м²/л\n(в заявке: краска белая матовая 10 л)", 5, "вед", 2340),
    ("Валик малярный с коротким ворсом 180 мм, с ручкой\n(в заявке: валик малярный 180 мм)", 25, "шт", 214),
    ("Смесь шпаклёвочная финишная белая, мешок 20 кг\n(в заявке: шпаклёвка финишная 20 кг)", 18, "меш", 800),
]

ITEM_10 = ("Сетка армирующая стеклосетая 50 г/м², ширина 50 мм, рулон 20 м\n"
           "(в заявке: лента армирующая стекловолоконная 50 мм)", 20, "рул", 320)

NBSP = "\u00A0"


def money(v: float) -> str:
    """131 786 ₽ / 109 821,67 ₽ — русский формат, неразрывные пробелы."""
    if abs(v - round(v)) < 1e-9:
        return f"{int(round(v)):,}".replace(",", NBSP) + NBSP + "₽"
    whole, frac = f"{v:,.2f}".split(".")
    return whole.replace(",", NBSP) + "," + frac + NBSP + "₽"


class InvoicePDF(FPDF):
    def footer(self):
        self.set_y(-12)
        self.set_font("dejavu", "", 7)
        self.set_text_color(*GRAY)
        self.cell(0, 6, f"Страница {self.page_no()} из {{nb}}", align="C")


def build(final: bool) -> str:
    rows = list(ITEMS) + ([ITEM_10] if final else [])
    total = sum(q * p for _, q, _, p in rows)
    base = round(total / 1.2, 2)          # сумма без НДС (НДС 20% включён в цену)
    vat = round(total - base, 2)          # НДС = total × 20/120

    pdf = InvoicePDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_font("dejavu", "", os.path.join(FONT_DIR, "DejaVuSans.ttf"))
    pdf.add_font("dejavu", "B", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf"))
    pdf.alias_nb_pages()
    pdf.set_margins(15, 12, 15)
    pdf.add_page()

    # ---- Шапка продавца ----
    pdf.set_fill_color(*BRAND)
    pdf.rect(15, 12, 3.5, 16, style="F")
    pdf.set_xy(21, 12)
    pdf.set_font("dejavu", "B", 14.5)
    pdf.set_text_color(*INK)
    pdf.cell(0, 6.5, SELLER["name"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(21)
    pdf.set_font("dejavu", "", 8)
    pdf.set_text_color(*GRAY)
    pdf.cell(0, 4.4, SELLER["inn"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(21)
    pdf.cell(0, 4.4, SELLER["addr"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_xy(115, 12.5)
    pdf.set_font("dejavu", "B", 14)
    pdf.set_text_color(*INK)
    pdf.cell(80, 7, "СЧЁТ № 417", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_xy(115, 20)
    pdf.set_font("dejavu", "", 9.5)
    pdf.set_text_color(*GRAY)
    pdf.cell(80, 4.6, "от 20 декабря 2026 г.", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_xy(115, 25)
    pdf.cell(80, 4.6, "к заявке № З-2026-0417 от 17.12.2026", align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    pdf.set_y(max(pdf.get_y(), 31))
    pdf.set_draw_color(*LINE)
    pdf.set_line_width(0.3)
    pdf.line(15, pdf.get_y(), 195, pdf.get_y())
    pdf.ln(2.5)

    # ---- Плательщик ----
    pdf.set_font("dejavu", "B", 8.5)
    pdf.set_text_color(*BRAND)
    pdf.cell(0, 4.6, "ПЛАТЕЛЬЩИК", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("dejavu", "B", 10.5)
    pdf.set_text_color(*INK)
    pdf.cell(0, 5.4, BUYER["name"], new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("dejavu", "", 8.5)
    for line in (BUYER["inn"], BUYER["addr"], BUYER["contact"], BUYER["bank"]):
        pdf.multi_cell(0, 4.4, line, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1.5)

    pdf.set_font("dejavu", "B", 8.5)
    pdf.set_text_color(*BRAND)
    pdf.cell(0, 4.6, "ПОСТАВЩИК ПО ЗАЯВКЕ", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("dejavu", "", 8.5)
    pdf.set_text_color(*INK)
    pdf.multi_cell(0, 4.4, f"{SELLER['bank']}. {SELLER['contacts']}",
                   align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(2)

    # ---- Таблица ----
    col_w = (8, 105, 18, 14, 22, 28)  # = 195
    headers = ("№", "Наименование товара (предложение / в заявке)", "Кол-во", "Ед.", "Цена", "Сумма")

    def table_header():
        pdf.set_font("dejavu", "B", 8)
        y = pdf.get_y()
        x = 15
        pdf.set_fill_color(239, 244, 255)
        for w, htxt in zip(col_w, headers):
            pdf.rect(x, y, w, 6.2, style="F")
            pdf.set_xy(x + 1, y + 1.2)
            pdf.cell(w - 2, 4, htxt,
                     align="L" if htxt in ("№", headers[1]) else "R",
                     new_x=XPos.RIGHT, new_y=YPos.TOP)
            x += w
        pdf.set_xy(15, y + 6.2)

    table_header()

    line_h = 3.7
    pdf.set_font("dejavu", "", 7.8)
    for i, (name, qty, unit, price) in enumerate(rows, start=1):
        row_h = max(1.6 + line_h * (len(name.split("\n")) + 1), 8.6)
        if pdf.get_y() + row_h > 277:
            pdf.add_page()
            table_header()
            pdf.set_font("dejavu", "", 7.8)

        y = pdf.get_y()
        if i % 2 == 0:
            pdf.set_fill_color(*ROWALT)
            pdf.rect(15, y, sum(col_w), row_h, style="F")
        pdf.set_xy(16, y + 2.2)
        pdf.cell(col_w[0] - 2, 4.5, str(i), align="C", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_xy(15 + col_w[0] + 1, y + 1.4)
        pdf.multi_cell(col_w[1] - 3, line_h, name, align="L",
                       new_x=XPos.LMARGIN, new_y=YPos.TOP)
        x = 15 + col_w[0] + col_w[1]
        pdf.set_xy(x, y + 2.2)
        pdf.cell(col_w[2], 4.5, str(qty), align="R", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(col_w[3], 4.5, unit, align="R", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(col_w[4], 4.5, money(price), align="R", new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("dejavu", "B", 8)
        pdf.cell(col_w[5] - 1, 4.5, money(qty * price), align="R",
                 new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("dejavu", "", 7.8)
        pdf.set_xy(15, y + row_h)
        pdf.set_draw_color(*LINE)
        pdf.line(15, pdf.get_y(), 195, pdf.get_y())

    # ---- Итоги ----
    pdf.ln(2)
    pdf.set_font("dejavu", "", 9)
    pdf.set_text_color(*INK)
    pdf.set_x(105)
    pdf.cell(45, 5.2, "Сумма без НДС:", align="R", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(45, 5.2, money(base), align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_x(105)
    pdf.cell(45, 5.2, "НДС 20%:", align="R", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(45, 5.2, money(vat), align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_fill_color(*BRAND)
    y0 = pdf.get_y() + 0.5
    pdf.rect(105, y0, 90, 8.5, style="F")
    pdf.set_xy(107, y0 + 1.4)
    pdf.set_font("dejavu", "B", 10.5)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(43, 5.6, "Итого к оплате:", align="R", new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(43, 5.6, money(total), align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_text_color(*INK)
    pdf.set_y(y0 + 8.5 + 2)

    # ---- Примечания ----
    pdf.set_font("dejavu", "B", 8.5)
    pdf.set_text_color(*BRAND)
    pdf.cell(0, 4.6, "Особые условия", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.set_font("dejavu", "", 8)
    pdf.set_text_color(*INK)
    if final:
        notes = [
            "1. Все 10 позиций заявки З-2026-0417 подобраны, предложение согласовано покупателем.",
            "2. Цены и наличие подтверждены поставщиками на 20.12.2026, действительны до 27.12.2026.",
            "3. Отгрузка — после поступления оплаты; сроки отгрузки по позициям — в кабинете покупателя. Счёт действителен 5 банковских дней.",
        ]
    else:
        notes = [
            "1. Счёт предварительный: подобрано 9 из 10 позиций заявки З-2026-0417.",
            "2. Позиция №10 (лента армирующая стекловолоконная 50 мм) в подборе и в счёт не включена — будет добавлена после подбора.",
            "3. Итоговая сумма может измениться после завершения подбора и согласования; цены действительны до 27.12.2026.",
        ]
    for n in notes:
        pdf.multi_cell(0, 4.4, n, align="L", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # ---- Подписи ----
    pdf.ln(3)
    pdf.set_font("dejavu", "", 8.5)
    pdf.set_text_color(*GRAY)
    pdf.cell(95, 4.6, "Поставщик _________________________",
             new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(0, 4.6, "Покупатель _________________________",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    pdf.ln(1)
    pdf.set_font("dejavu", "", 7.5)
    pdf.cell(95, 4.2, "/ Соколов И. С., менеджер сопровождения /",
             new_x=XPos.RIGHT, new_y=YPos.TOP)
    pdf.cell(0, 4.2, "/ Петрова А. В., менеджер по закупкам /",
             new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    out = os.path.join(ASSETS, "invoice-final.pdf" if final else "invoice.pdf")
    pdf.output(out)
    return out, len(pdf.pages), total


if __name__ == "__main__":
    os.makedirs(ASSETS, exist_ok=True)
    for flag in (False, True):
        path, pages, total = build(flag)
        kind = "итоговый" if flag else "предварительный"
        print(f"OK [{kind}] {path} — страниц: {pages}, итог: {total} руб.")
