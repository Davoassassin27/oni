pub mod api;
pub mod app;
pub mod logo;
pub mod splash;
pub mod ui;

use std::io::{self, IsTerminal};
use std::time::Duration;

use anyhow::{Context, Result};
use crossterm::{
    cursor::{Hide, Show},
    event::{self, Event, KeyEventKind},
    execute,
    terminal::{EnterAlternateScreen, LeaveAlternateScreen, disable_raw_mode, enable_raw_mode},
};
use ratatui::{Terminal, backend::CrosstermBackend};

use crate::api::Client;
use crate::app::App;

#[derive(Clone, Debug)]
pub struct Options {
    pub url: String,
    pub token: Option<String>,
    pub interval: u64,
    pub no_intro: bool,
}

impl Default for Options {
    fn default() -> Self {
        Self {
            url: "http://127.0.0.1:7766".into(),
            token: None,
            interval: 2,
            no_intro: false,
        }
    }
}

pub fn run(options: Options) -> Result<()> {
    if !io::stdout().is_terminal() {
        anyhow::bail!("oni needs an interactive terminal for the TUI");
    }

    enable_raw_mode().context("cannot enable raw mode")?;
    let mut stdout = io::stdout();
    execute!(stdout, EnterAlternateScreen, Hide).context("cannot enter the alternate screen")?;

    let hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |info| {
        let _ = disable_raw_mode();
        let _ = execute!(io::stdout(), LeaveAlternateScreen, Show);
        hook(info);
    }));
    let _guard = TerminalGuard;

    let backend = CrosstermBackend::new(stdout);
    let mut terminal = Terminal::new(backend).context("cannot create the terminal")?;
    terminal.clear().ok();

    splash::play(&mut terminal, options.no_intro).context("cannot play the TUI intro")?;
    terminal.clear().ok();

    let mut app = App::new(
        Client::new(options.url, options.token),
        Duration::from_secs(options.interval.max(1)),
    );
    app.refresh();

    loop {
        terminal
            .draw(|frame| ui::draw(frame, &app))
            .context("cannot draw the TUI")?;

        if event::poll(Duration::from_millis(250)).context("cannot poll terminal events")?
            && let Event::Key(key) = event::read().context("cannot read terminal events")?
            && key.kind == KeyEventKind::Press
        {
            app.handle_key(key);
        }

        app.tick();
        if app.quit {
            break;
        }
    }

    terminal.clear().ok();
    Ok(())
}

struct TerminalGuard;

impl Drop for TerminalGuard {
    fn drop(&mut self) {
        let _ = disable_raw_mode();
        let _ = execute!(io::stdout(), LeaveAlternateScreen, Show);
    }
}
