use std::time::{Duration, Instant};

use crossterm::event::{self, Event, KeyEventKind};
use ratatui::{
    Terminal,
    backend::Backend,
    layout::{Alignment, Constraint, Layout, Rect},
    style::{Color, Modifier, Style},
    text::{Line, Span, Text},
    widgets::{Block, Paragraph},
};

use crate::logo;

const SUMI: Color = Color::Rgb(11, 11, 12);
const HUESO: Color = Color::Rgb(243, 239, 230);
const CENIZA: Color = Color::Rgb(139, 133, 122);
const KINTSUGI: Color = Color::Rgb(201, 162, 39);
const LINE: Color = Color::Rgb(38, 36, 31);

const REVEAL_STEP: Duration = Duration::from_millis(14);
const HOLD: Duration = Duration::from_millis(280);

/// Draw the pixel hannya splash in the already-open alternate screen.
/// It returns early on a key press, `--no-intro`, `ONI_TUI_INTRO=0`, or a
/// terminal too small to fit the mark.
pub fn play<B: Backend>(terminal: &mut Terminal<B>, no_intro: bool) -> anyhow::Result<()> {
    if no_intro || std::env::var("ONI_TUI_INTRO").is_ok_and(|value| value == "0") {
        return Ok(());
    }

    let size = terminal.size()?;
    if size.width < 56 || size.height < 30 {
        return Ok(());
    }

    let started = Instant::now();
    let mut skipped = false;
    loop {
        let elapsed = started.elapsed();
        let revealed = (elapsed.as_millis() / REVEAL_STEP.as_millis()) as usize;
        let big = size.width >= 72 && size.height >= 34;
        let hannya = if big {
            logo::HANNYA_32
        } else {
            logo::HANNYA_16
        };
        let hannya_lines: Vec<&str> = hannya.lines().collect();
        let total_lines = hannya_lines.len();
        let revealed = revealed.min(total_lines);
        let wordmark_visible = revealed >= total_lines;
        let progress = (revealed as f32 / total_lines as f32).min(1.0);

        terminal.draw(|frame| {
            draw_frame(
                frame,
                hannya_lines.as_slice(),
                revealed,
                wordmark_visible,
                progress,
                big,
            );
        })?;

        if event::poll(Duration::from_millis(16))?
            && let Ok(Event::Key(key)) = event::read()
            && key.kind == KeyEventKind::Press
        {
            skipped = true;
            break;
        }
        if wordmark_visible && elapsed >= REVEAL_STEP * total_lines as u32 + HOLD {
            break;
        }
        if elapsed > Duration::from_secs(4) {
            break;
        }
    }

    if skipped {
        // Leave a complete frame on screen for a beat instead of a partial mark.
        let size = terminal.size()?;
        let big = size.width >= 72 && size.height >= 34;
        let hannya = if big {
            logo::HANNYA_32
        } else {
            logo::HANNYA_16
        };
        let hannya_lines: Vec<&str> = hannya.lines().collect();
        terminal.draw(|frame| {
            draw_frame(
                frame,
                hannya_lines.as_slice(),
                hannya_lines.len(),
                true,
                1.0,
                big,
            );
        })?;
        std::thread::sleep(Duration::from_millis(120));
    }

    Ok(())
}

fn draw_frame(
    frame: &mut ratatui::Frame<'_>,
    hannya_lines: &[&str],
    revealed: usize,
    wordmark_visible: bool,
    progress: f32,
    big: bool,
) {
    let area = frame.area();
    frame.render_widget(Block::default().style(Style::default().bg(SUMI)), area);

    let mark_height = hannya_lines.len() as u16;
    let wordmark_height = if wordmark_visible { 9 } else { 0 };
    let content_height = mark_height + wordmark_height + 4;
    let top = area.height.saturating_sub(content_height) / 2;
    let content = Rect {
        x: area.x,
        y: area.y + top,
        width: area.width,
        height: content_height.min(area.height),
    };

    let chunks = Layout::vertical([
        Constraint::Length(mark_height.min(content.height)),
        Constraint::Length(wordmark_height.min(content.height.saturating_sub(mark_height))),
        Constraint::Length(3),
    ])
    .split(content);

    let mark: Vec<Line> = hannya_lines
        .iter()
        .take(revealed)
        .map(|line| Line::from(Span::styled(*line, Style::default().fg(KINTSUGI))))
        .collect();
    frame.render_widget(
        Paragraph::new(Text::from(mark)).alignment(Alignment::Center),
        chunks[0],
    );

    if wordmark_visible {
        let mark_lines: Vec<Line> = logo::WORDMARK
            .lines()
            .map(|line| Line::from(Span::styled(line, Style::default().fg(HUESO))))
            .collect();
        frame.render_widget(
            Paragraph::new(Text::from(mark_lines)).alignment(Alignment::Center),
            chunks[1],
        );
    }

    let width = area.width.min(if big { 62 } else { 46 });
    let filled = (progress * width as f32).round() as usize;
    let bar = Line::from(vec![
        Span::styled("━".repeat(filled), Style::default().fg(KINTSUGI)),
        Span::styled(
            "─".repeat(width as usize - filled),
            Style::default().fg(LINE),
        ),
    ]);

    let label = if wordmark_visible {
        Line::from(vec![
            Span::styled(logo::DESCRIPTOR, Style::default().fg(KINTSUGI)),
            Span::raw("   "),
            Span::styled("v0.1.0", Style::default().fg(CENIZA)),
        ])
    } else {
        Line::from(Span::styled(
            "loading the local daemon",
            Style::default().fg(CENIZA),
        ))
    };

    frame.render_widget(
        Paragraph::new(vec![
            bar,
            Line::from(""),
            label.alignment(Alignment::Center),
            Line::from(Span::styled(
                "press any key to skip",
                Style::default().fg(CENIZA).add_modifier(Modifier::DIM),
            ))
            .alignment(Alignment::Center),
        ])
        .alignment(Alignment::Center),
        chunks[2],
    );
}

#[cfg(test)]
mod tests {
    use super::*;
    use ratatui::{Terminal, backend::TestBackend};

    #[test]
    fn splash_fits_a_normal_terminal() {
        let backend = TestBackend::new(100, 42);
        let mut terminal = Terminal::new(backend).unwrap();
        let lines = crate::logo::HANNYA_32.lines().collect::<Vec<_>>();
        terminal
            .draw(|frame| draw_frame(frame, &lines, lines.len(), true, 1.0, true))
            .unwrap();
        let buffer = terminal.backend().buffer();
        let text: String = buffer.content.iter().map(|cell| cell.symbol()).collect();
        assert!(text.contains("AGENTIC"));
        assert!(text.contains("AGENTIC DEVELOPMENT ENVIRONMENT"));
    }
}
