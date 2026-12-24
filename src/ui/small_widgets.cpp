// SPDX-License-Identifier: AGPL-3.0-only
//
// Chrono Thumbnails, a program that makes thumbnail sheets of video files.
// Copyright (C) 2026 Rob Vandenberg <RobVandenberg64@gmail.com>

#include "ui/small_widgets.h"

#include "chrono/look/program_scale.h"
#include "ui/own_windows.h"

#include <QApplication>
#include <QEvent>
#include <QGridLayout>
#include <QPlainTextDocumentLayout>
#include <QResizeEvent>
#include <QStyle>
#include <QTextBlock>
#include <QTextDocument>

#include <cmath>

// --- Version ------------------------------------------------------------
// small_widgets.cpp 4.0.162

// --- Version history ----------------------------------------------------
// v4.0.162: Initial release in C++, converted from the Python version 3.1.161
using namespace Qt::StringLiterals;
using chrono::scaledSize;
using chrono::whenScaled;

namespace thumbnails {

QFont fixedFont()
{
    QFont font(u"Noto Sans Mono"_s);
    font.setStyleHint(QFont::Monospace);
    return font;
}

void makeOneLineHigh(QWidget *button)
{
    whenScaled(button, [button] { button->setFixedHeight(button->fontMetrics().height()); });
}

ColourButton::ColourButton(QWidget *parent) : QPushButton(parent)
{
    setAutoDefault(false);
    whenScaled(this, [this] { fit(); });
    connect(this, &QPushButton::clicked, this, [this] {
        if (const std::optional<QColor> colour = askColour(this, QColor(m_colour)); colour && colour->isValid()) {
            setColour(colour->name());
            emit chosen(m_colour);
        }
    });
}

void ColourButton::setColour(const QString &colour)
{
    m_colour = colour;
    paint();
}

void ColourButton::paint()
{
    constexpr int Darker = 130;
    const QColor own(m_colour);
    const QColor window = QApplication::palette().color(QPalette::Active, QPalette::Window);
    const QColor off((own.red() + window.red()) / 2, (own.green() + window.green()) / 2, (own.blue() + window.blue()) / 2);
    const auto state = [](const QColor &face) {
        return u"background-color: %1; color: %2; border-color: %3;"_s.arg(face.name(), face.lightness() > 127 ? u"#000000"_s : u"#ffffff"_s,
                                                                         (face.lightness() > 40 ? face.darker(Darker) : QColor(Qt::gray)).name());
    };
    const QString look = u"QPushButton { border: %1px solid; border-radius: %2px; %3 } QPushButton:disabled { %4 } QPushButton:focus { border-color: palette(highlight); }"_s
                             .arg(scaledSize(1)).arg(scaledSize(3)).arg(state(own), state(off));
    if (look != styleSheet())  // setting it changes the palette, which asks for this again
        setStyleSheet(look);
}

void ColourButton::fit()
{
    constexpr int Width = 60;
    const int word = fontMetrics().horizontalAdvance(text()) + 2 * style()->pixelMetric(QStyle::PM_ButtonMargin, nullptr, this)
                     + 2 * style()->pixelMetric(QStyle::PM_DefaultFrameWidth, nullptr, this);
    setFixedSize(std::max(scaledSize(Width), word), QPushButton().sizeHint().height());
    if (!m_colour.isEmpty())
        paint();
}

void ColourButton::changeEvent(QEvent *event)
{
    QPushButton::changeEvent(event);
    if (event->type() == QEvent::LanguageChange || event->type() == QEvent::PaletteChange)
        QMetaObject::invokeMethod(this, [this] { fit(); }, Qt::QueuedConnection);  // after its word or the theme changed
}

LinesBox::LinesBox(QWidget *parent) : QPlainTextEdit(parent)
{
    setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Preferred);  // no higher than it wants
    setTabChangesFocus(true);
    setLineWrapMode(NoWrap);
    setHorizontalScrollBarPolicy(Qt::ScrollBarAlwaysOff);
    setFont(fixedFont());
    whenScaled(this, [this] { fitLines(); });
    connect(this, &QPlainTextEdit::textChanged, this, &LinesBox::fitLines);
}

int LinesBox::roomFor(int lines) const
{
    // Laid out as the box lays out its own text: the font alone gives another height
    QTextDocument paper;
    paper.setDocumentLayout(new QPlainTextDocumentLayout(&paper));
    paper.setDefaultFont(font());
    paper.setDocumentMargin(document()->documentMargin());
    paper.setPlainText(QString(lines, u'\n'));
    const double line = paper.documentLayout()->blockBoundingRect(paper.firstBlock()).height();
    return int(std::ceil(lines * line + 2 * paper.documentMargin())) + 2 * frameWidth() + 1;
}

void LinesBox::fitLines()
{
    constexpr int LeastLines = 2;
    constexpr int OwnHeight = 120;
    setMinimumHeight(roomFor(LeastLines));
    m_wanted = std::max(scaledSize(OwnHeight), roomFor(std::max(LeastLines, blockCount())));
    updateGeometry();
}

QSize LinesBox::sizeHint() const
{
    return {QPlainTextEdit::sizeHint().width(), std::max(m_wanted, minimumHeight())};
}

QSize LinesBox::minimumSizeHint() const
{
    return {QPlainTextEdit::minimumSizeHint().width(), minimumHeight()};
}

WrappingLabel::WrappingLabel(const QString &text, QWidget *parent) : QLabel(text, parent)
{
    setWordWrap(true);
    setAlignment(Qt::AlignLeft | Qt::AlignTop);
}

QSize WrappingLabel::sizeHint() const
{
    return {QLabel::sizeHint().width(), minimumHeight()};
}

void WrappingLabel::resizeEvent(QResizeEvent *event)
{
    QLabel::resizeEvent(event);
    const int height = QLabel::heightForWidth(event->size().width());
    if (height > 0 && height != minimumHeight())
        setMinimumHeight(height);
}

LayoutBox::LayoutBox(QWidget *parent) : QPlainTextEdit(parent)
{
    constexpr int CellsAcross = 10;
    setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Fixed);
    setTabChangesFocus(true);
    setLineWrapMode(NoWrap);  // a line of the box is a row of cells
    setFont(fixedFont());
    whenScaled(this, [this] {
        const int frame = 2 * (frameWidth() + int(document()->documentMargin()));
        setMinimumWidth(fontMetrics().horizontalAdvance(QString(CellsAcross, u'#')) + frame);
    });
}

int LayoutBox::highOf() const
{
    const int shown = isVisible() ? width() : 0;  // before it shows, its width is not its own
    return int(std::nearbyint(std::max(shown, minimumWidth()) * 9.0 / 16.0));
}

QSize LayoutBox::sizeHint() const
{
    return {QPlainTextEdit::sizeHint().width(), highOf()};
}

QSize LayoutBox::minimumSizeHint() const
{
    return {minimumWidth(), highOf()};
}

void LayoutBox::resizeEvent(QResizeEvent *event)
{
    QPlainTextEdit::resizeEvent(event);
    if (event->size().width() != event->oldSize().width())
        updateGeometry();
}

namespace {
constexpr int WordGap = 6;
constexpr int AnswerGap = 6;
constexpr int Indent = 24;
}  // namespace

AnswersOfLabel::AnswersOfLabel(QLabel *label, QWidget *answers) : m_label(label), m_answers(answers), m_grid(new QGridLayout(this))
{
    m_grid->setContentsMargins(0, 0, 0, 0);
    put(false);
}

int AnswersOfLabel::widthBeside() const
{
    return m_label->sizeHint().width() + scaledSize(WordGap) + m_answers->sizeHint().width();
}

void AnswersOfLabel::put(bool below)
{
    m_grid->removeWidget(m_label);
    m_grid->removeWidget(m_answers);
    m_grid->setHorizontalSpacing(scaledSize(WordGap));
    m_grid->setVerticalSpacing(scaledSize(AnswerGap));
    if (below) {
        m_grid->addWidget(m_label, 0, 0, 1, 2, Qt::AlignTop);
        m_grid->addWidget(m_answers, 1, 1, Qt::AlignTop);
    } else {
        m_grid->addWidget(m_label, 0, 0, Qt::AlignTop);
        m_grid->addWidget(m_answers, 0, 1, Qt::AlignTop);
    }
    m_grid->setColumnMinimumWidth(0, below ? std::max(0, scaledSize(Indent) - scaledSize(WordGap)) : 0);
    m_grid->invalidate();
    updateGeometry();
}

QSize NarrowSpinBox::sizeHint() const
{
    constexpr int Narrower = 50;
    const QSize own = QSpinBox::sizeHint();
    return {own.width() - scaledSize(Narrower), own.height()};
}

QSize NarrowSpinBox::minimumSizeHint() const
{
    const QSize own = QSpinBox::minimumSizeHint();
    return {std::min(own.width(), sizeHint().width()), own.height()};
}

}  // namespace thumbnails
