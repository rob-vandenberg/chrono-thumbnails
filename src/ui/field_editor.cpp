// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/field_editor.h"

#include "chrono/look/exact_font.h"
#include "chrono/look/program_scale.h"
#include "chrono/look/scaled_sizes.h"
#include "core/header_text.h"
#include "core/special_grid.h"
#include "core/texts.h"
#include "core/video_names.h"
#include "ui/extensions_window.h"
#include "ui/language_switch.h"
#include "ui/own_windows.h"
#include "ui/small_widgets.h"

#include <QAbstractItemView>
#include <QButtonGroup>
#include <QCheckBox>
#include <QComboBox>
#include <QDoubleSpinBox>
#include <QFontInfo>
#include <QHBoxLayout>
#include <QLineEdit>
#include <QMenu>
#include <QRadioButton>
#include <QStyleOptionComboBox>

// --- Version ------------------------------------------------------------
// field_editor.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;
using chrono::scaledSize;
using chrono::whenScaled;

namespace thumbnails {

namespace {

constexpr int Wide = 1'000'000'000;  // the range of a number box: the program has no limits of its own (D-007)
constexpr int NumberWidth = 80;
constexpr int TextWidth = 170;
constexpr int LineSpacing = 6;

bool isRound(const Field &field)
{
    return field.style == Style::Radio || field.style == Style::RadioDown;
}

QHBoxLayout *rowIn(QWidget *owner)
{
    owner->setSizePolicy(QSizePolicy::Maximum, QSizePolicy::Preferred);
    auto *row = new QHBoxLayout(owner);
    row->setContentsMargins(0, 0, 0, 0);
    chrono::setScaledSpacing(row, LineSpacing);
    return row;
}

int widthFor(QComboBox *list, const QString &text)
{
    class Opened : public QComboBox {
    public:
        using QComboBox::initStyleOption;
    };
    QStyleOptionComboBox option;
    static_cast<const Opened *>(list)->initStyleOption(&option);
    const QFontMetrics metrics = list->fontMetrics();
    return list->style()->sizeFromContents(QStyle::CT_ComboBox, &option, QSize(metrics.horizontalAdvance(text), metrics.height()), list).width();
}

// The list is as wide as the choice it shows; opened, it is wide enough for every one
void fitToChoice(QComboBox *list)
{
    int widest = 0;
    for (int at = 0; at < list->count(); ++at)
        widest = std::max(widest, widthFor(list, list->itemText(at)));
    list->view()->setMinimumWidth(widest);
    list->setFixedWidth(widthFor(list, list->currentText()));
}

QString fontText(const QString &family, int size, bool bold)
{
    return translated(bold ? QT_TRANSLATE_NOOP("ChronoThumbnails", "{family}, Bold, {size}")
                           : QT_TRANSLATE_NOOP("ChronoThumbnails", "{family}, {size}"),
                      {{"family", family}, {"size", QString::number(size)}});
}

}  // namespace

FieldEditor::FieldEditor(const Field &field, const FieldAccess &access, QObject *parent) : QObject(parent), m_field(field), m_access(access)
{
    if (isRound(field)) {
        makeRound();
    } else {
        switch (field.kind) {
        case Kind::Yes:
            makeTickBox();
            break;
        case Kind::Whole:
            field.style == Style::Preset ? makePreset() : makeWhole();
            break;
        case Kind::Number:
            makeNumber();
            break;
        case Kind::Choice:
            field.style == Style::Menu ? makeMenu() : makeList();
            break;
        case Kind::Colour:
            makeColour();
            break;
        case Kind::Font:
            makeFont();
            break;
        case Kind::Path:
            makePath();
            break;
        case Kind::Text:
            field.style == Style::Extensions ? makeExtensions()
            : field.style == Style::Picture  ? makeLayoutBox()
            : field.style == Style::Template ? makeTemplate()
                                             : makeLine();
            break;
        }
    }
    showTranslated(m_widget, [this] { m_widget->setToolTip(hover()); });
}

QString FieldEditor::hover() const
{
    const QString own = *m_field.hover ? translated(m_field.hover) : QString();
    if (!m_reason)
        return own;
    return translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{reason}. {hover}"), {{"reason", translated(m_reason)}, {"hover", own}}).trimmed();
}

void FieldEditor::report(const FieldValue &value)
{
    if (!m_isShowing)
        m_access.change(m_field.keyText(), value);
}

void FieldEditor::show(const FieldValue &value)
{
    m_isShowing = true;
    m_show(value);
    m_isShowing = false;
}

QLabel *FieldEditor::makeLabel()
{
    m_label = new QLabel;
    showTranslated(m_label, [this] {
        m_label->setText(translated(m_field.label));
        m_label->setToolTip(hover());
    });
    if (m_field.style == Style::RadioDown)
        m_label->setAlignment(Qt::AlignLeft | Qt::AlignTop);
    return m_label;
}

QLabel *FieldEditor::makeAfter()
{
    m_after = new QLabel;
    showTranslated(m_after, [this] {
        m_after->setText(translated(m_field.after));
        m_after->setToolTip(hover());
    });
    return m_after;
}

void FieldEditor::setIdle(const char *reason)
{
    m_reason = reason;
    const QString tip = hover();
    for (QWidget *widget : std::initializer_list<QWidget *>{m_widget, m_label, m_after}) {
        if (widget) {
            widget->setEnabled(!reason);
            widget->setToolTip(tip);
        }
    }
}

void FieldEditor::makeRound()
{
    constexpr int AnswersBeside = 12;
    const bool isDown = m_field.style == Style::RadioDown;
    m_widget = new QWidget;
    auto *answers = new QBoxLayout(isDown ? QBoxLayout::TopToBottom : QBoxLayout::LeftToRight, m_widget);
    answers->setContentsMargins(0, 0, 0, 0);
    chrono::setScaledSpacing(answers, isDown ? LineSpacing : AnswersBeside);
    auto *group = new QButtonGroup(m_widget);
    for (const Choice &choice : m_field.choices) {
        auto *button = new QRadioButton;
        showTranslated(button, [button, shown = choice.shown] { button->setText(translated(shown)); });
        makeOneLineHigh(button);
        group->addButton(button);
        auto *line = new QHBoxLayout;
        chrono::setScaledSpacing(line, LineSpacing);
        line->addWidget(button);
        if (isDown)
            line->addStretch();
        answers->addLayout(line);
        const QString value = QString::fromLatin1(choice.value);
        m_options.emplace(value, button);
        m_lines.insert(value, line);
        connect(button, &QRadioButton::toggled, this, [this, value](bool checked) {
            if (checked)
                report(m_field.kind == Kind::Yes ? FieldValue(value == "on"_L1) : FieldValue(value));
        });
    }
    if (!isDown)
        answers->addStretch();
    m_show = [this](const FieldValue &value) {
        const bool *yes = std::get_if<bool>(&value);
        m_options.at(yes ? (*yes ? u"on"_s : u"off"_s) : std::get<QString>(value))->setChecked(true);
    };
}

void FieldEditor::makeTickBox()
{
    auto *box = new QCheckBox;
    showTranslated(box, [this, box] { box->setText(translated(m_field.label)); });
    makeOneLineHigh(box);
    connect(box, &QCheckBox::toggled, this, [this](bool on) { report(on); });
    m_widget = box;
    m_show = [box](const FieldValue &value) { box->setChecked(std::get<bool>(value)); };
}

void FieldEditor::makeWhole()
{
    auto *box = new QSpinBox;
    box->setRange(-Wide, Wide);
    if (m_field.keyText() == "randomize_percent"_L1)
        chrono::setScaledFixedWidth(box, 40);  // made for two digits
    else
        chrono::setScaledMaximumWidth(box, NumberWidth);
    connect(box, &QSpinBox::valueChanged, this, [this](int value) { report(value); });
    m_widget = box;
    m_show = [box](const FieldValue &value) { box->setValue(std::get<int>(value)); };
}

void FieldEditor::makeNumber()
{
    auto *box = new QDoubleSpinBox;
    box->setRange(-Wide, Wide);
    box->setDecimals(2);
    chrono::setScaledMaximumWidth(box, NumberWidth);
    connect(box, &QDoubleSpinBox::valueChanged, this, [this](double value) { report(value); });
    m_widget = box;
    m_show = [box](const FieldValue &value) { box->setValue(std::get<double>(value)); };
}

void FieldEditor::makeList()
{
    auto *list = new QComboBox;
    for (const Choice &choice : m_field.choices)
        list->addItem(QString(), QString::fromLatin1(choice.value));
    showTranslated(list, [this, list] {
        for (int at = 0; at < list->count(); ++at)
            list->setItemText(at, translated(m_field.choices[size_t(at)].shown));
        fitToChoice(list);
    });
    whenScaled(list, [list] { fitToChoice(list); });
    connect(list, &QComboBox::currentIndexChanged, this, [this, list] {
        fitToChoice(list);
        report(list->currentData().toString());
    });
    m_widget = list;
    m_show = [list](const FieldValue &value) { list->setCurrentIndex(list->findData(std::get<QString>(value))); };
}

void FieldEditor::makeMenu()
{
    auto *button = new QPushButton;
    button->setAutoDefault(false);
    auto *menu = new QMenu(button);
    button->setMenu(menu);
    const auto showWords = [this, button] {
        const QString chosen = button->property("chosen").toString();
        for (const Choice &choice : m_field.choices) {
            if (chosen == QLatin1StringView(choice.value))
                button->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Change ({choice})"), {{"choice", translated(choice.shown)}}));
        }
    };
    m_show = [button, showWords](const FieldValue &value) {
        button->setProperty("chosen", std::get<QString>(value));
        showWords();
    };
    for (const Choice &choice : m_field.choices) {
        QAction *action = menu->addAction(QString());
        action->setData(QString::fromLatin1(choice.value));
        connect(action, &QAction::triggered, this, [this, action] {
            show(action->data().toString());
            report(action->data().toString());
        });
    }
    showTranslated(button, [this, menu, showWords] {
        for (qsizetype at = 0; at < menu->actions().size(); ++at)
            menu->actions().at(at)->setText(translated(m_field.choices[size_t(at)].shown));
        showWords();
    });
    m_widget = button;
}

void FieldEditor::makeColour()
{
    auto *button = new ColourButton;
    showTranslated(button, [button] { button->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Color"))); });
    connect(button, &ColourButton::chosen, this, [this](const QString &colour) { report(colour); });
    m_widget = button;
    m_show = [button](const FieldValue &value) { button->setColour(std::get<QString>(value)); };
}

void FieldEditor::makeFont()
{
    const char *sizeKey = m_field.parts[0];
    const char *boldKey = m_field.parts[1];
    m_widget = new QWidget;
    auto *row = rowIn(m_widget);
    auto *button = new QPushButton;
    button->setAutoDefault(false);
    auto *shown = new QLabel;
    row->addWidget(button);
    row->addWidget(shown);
    row->addStretch();
    const auto showFont = [this, shown, sizeKey, boldKey](const FieldValue &family) {
        shown->setText(fontText(std::get<QString>(family), std::get<int>(m_access.current(sizeKey)), std::get<bool>(m_access.current(boldKey))));
    };
    m_show = showFont;
    showTranslated(button, [this, button, showFont] {
        button->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Choose font")));
        showFont(m_access.current(m_field.key));
    });
    connect(button, &QPushButton::clicked, this, [this, button, showFont, sizeKey, boldKey] {
        QFont before(std::get<QString>(m_access.current(m_field.key)));
        before.setPointSize(std::max(1, std::get<int>(m_access.current(sizeKey))));
        before.setBold(std::get<bool>(m_access.current(boldKey)));
        const std::optional<QFont> chosen =
            chrono::chooseFont(button->window(), before, translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Choose font")));
        // A font this computer lacks shows as a stand-in, which is no choice of the person
        if (!chosen || (chosen->pointSize() == before.pointSize() && chosen->bold() == before.bold()
                        && (chosen->family() == before.family() || chosen->family() == QFontInfo(before).family())))
            return;
        report(chosen->family());
        m_access.change(QString::fromLatin1(sizeKey), chosen->pointSize());
        m_access.change(QString::fromLatin1(boldKey), chosen->bold());
        showFont(chosen->family());
    });
}

void FieldEditor::makeLine()
{
    auto *line = new QLineEdit;
    chrono::setScaledFixedWidth(line, TextWidth);
    connect(line, &QLineEdit::textChanged, this, [this](const QString &text) { report(text); });
    m_widget = line;
    m_show = [line](const FieldValue &value) { line->setText(std::get<QString>(value)); };
}

void FieldEditor::makePath()
{
    makeLine();
    auto *line = static_cast<QLineEdit *>(m_widget);
    m_widget = new QWidget;
    auto *row = rowIn(m_widget);
    auto *button = new QPushButton;
    button->setAutoDefault(false);
    showTranslated(button, [button] { button->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Choose…"))); });
    row->addWidget(line);
    row->addWidget(button);
    connect(button, &QPushButton::clicked, this, [this, line] {
        const QString file = askOpenFile(m_widget, {translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Choose image")), line->text(), translated(Pictures), u"choose_image"_s});
        if (!file.isEmpty())
            line->setText(file);
    });
}

void FieldEditor::makePreset()
{
    m_widget = new QWidget;
    auto *row = rowIn(m_widget);
    auto *box = new QSpinBox;
    box->setRange(-Wide, Wide);  // a number without a preset fails its video with a message
    chrono::setScaledMaximumWidth(box, NumberWidth);
    auto *picture = new QLabel;
    picture->setFont(fixedFont());
    picture->setTextFormat(Qt::PlainText);
    row->addWidget(box, 0, Qt::AlignTop);
    row->addWidget(picture, 0, Qt::AlignTop);
    const auto draw = [box, picture] {
        const int number = box->value();
        picture->setText(number >= 1 && size_t(number) <= presets().size()
                             ? layoutPicture(presets()[size_t(number) - 1])
                             : translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "No preset {number}"), {{"number", QString::number(number)}}));
    };
    connect(box, &QSpinBox::valueChanged, this, [this, draw](int number) {
        draw();
        report(number);
    });
    showTranslated(picture, draw);
    m_show = [box, draw](const FieldValue &value) {
        box->setValue(std::get<int>(value));
        draw();
    };
}

void FieldEditor::makeLayoutBox()
{
    auto *box = new LayoutBox;
    connect(box, &QPlainTextEdit::textChanged, this, [this, box] { report(box->toPlainText()); });
    m_widget = box;
    m_show = [box](const FieldValue &value) { box->setPlainText(std::get<QString>(value)); };
}

void FieldEditor::makeTemplate()
{
    constexpr int LeastWidth = 260;
    m_widget = new QWidget;
    auto *column = new QVBoxLayout(m_widget);
    column->setContentsMargins(0, 0, 0, 0);
    chrono::setScaledSpacing(column, LineSpacing);
    auto *box = new LinesBox;
    chrono::setScaledMinimumWidth(box, LeastWidth);
    // The variables as links: a click puts one where the cursor is
    QStringList links;
    for (size_t at = 0; at < headerVariables().size(); ++at)
        links += u"<a href=\"%1\" style=\"text-decoration:none\">%2</a>"_s.arg(at).arg(QLatin1StringView(headerVariables()[at].name));
    auto *variables = new WrappingLabel(links.join(u' '));
    variables->setTextFormat(Qt::RichText);
    variables->setTextInteractionFlags(Qt::LinksAccessibleByMouse);
    whenScaled(variables, [variables] {
        int widest = 0;
        for (const Variable &variable : headerVariables())
            widest = std::max(widest, variables->fontMetrics().horizontalAdvance(QLatin1StringView(variable.name)));
        variables->setMinimumWidth(widest);
    });
    auto *word = new QLabel;
    showTranslated(word, [word] { word->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Variables:"))); });
    auto *legend = new QHBoxLayout;
    chrono::setScaledSpacing(legend, LineSpacing);
    legend->addWidget(word, 0, Qt::AlignTop);
    legend->addWidget(variables, 1);
    column->addWidget(box);
    column->addLayout(legend);
    connect(box, &QPlainTextEdit::textChanged, this, [this, box] { report(box->toPlainText()); });
    connect(variables, &QLabel::linkActivated, this, [box](const QString &link) {
        box->insertPlainText(QString::fromLatin1(headerVariables().at(link.toUInt()).name));
        box->setFocus();
    });
    connect(variables, &QLabel::linkHovered, this, [variables](const QString &link) {
        variables->setToolTip(link.isEmpty() ? QString()
                                             : translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "{meaning}: click to put it where the cursor is"),
                                                          {{"meaning", translated(headerVariables().at(link.toUInt()).meaning)}}));
    });
    m_show = [box](const FieldValue &value) { box->setPlainText(std::get<QString>(value)); };
}

void FieldEditor::makeExtensions()
{
    auto *button = new QPushButton;
    button->setAutoDefault(false);
    const auto showCount = [button] {
        const qsizetype ticked = chosenExtensions(button->property("extensions").toString()).size();
        button->setText(translated(QT_TRANSLATE_NOOP("ChronoThumbnails", "Video Extensions… ({picked} of {known})"),
                                   {{"picked", QString::number(ticked)}, {"known", QString::number(knownExtensions().size())}}));
    };
    m_show = [button, showCount](const FieldValue &value) {
        button->setProperty("extensions", std::get<QString>(value));
        showCount();
    };
    showTranslated(button, showCount);
    connect(button, &QPushButton::clicked, this, [this, button] {
        ExtensionsWindow window(button->property("extensions").toString(), button->window());
        if (window.exec() != QDialog::Accepted)
            return;
        show(window.text());
        report(window.text());
    });
    m_widget = button;
}

}  // namespace thumbnails
