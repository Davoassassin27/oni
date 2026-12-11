/// The Shiro Hannya as a 32-column half-block mask, traced from the brand
/// book's terminal treatment. Each character is two vertical pixels, so the
/// mask keeps its proportions in a character cell. Gold is applied by the
/// renderer, not embedded here.
pub const HANNYA_32: &str = r#"  ▀█                        ██
  ▄██                      ███
   ███    ▄▄▄ ▄███ ▄▄▄    ███
    ███▄  █▀ ██████ ▀█  ▄███
     ███  ▀▄████████▄▀  ███
      ▀  ▄████████████▄  ▀▀
    ▄  ███████▀██▀███████  ▄
   ▀█▀ █ ▀▀▀▀▀ ██ ▀▀▀▀▀ █ ▀█▀
    █  █       ██       █ ██
    ██ ██▄▄   █▀▀█   ▄▄██ ██
    ██ ▄████▀▀▀▄ ▀▀▀████▄ ██
       ██▀ ▀██▄▄▄▄██▀  ██
       ▀█▄▀▄  ▀▀▀▀  ▄▀ █▀
        ▀█▄ █ ████ █▀▄█▀
         ▀█▄▀▀▀▄▄▀▀▀▄█▀
           ██▄████▄██▀
            ▀▀▀  ▀▀▀"#;

/// Compact half-block mask for help panels, empty states and narrow terminals.
pub const HANNYA_16: &str = r#" ▄            ▄
 ██    ▄▄    ██
  ██ ▀████▀ ██
   ▀▄██████▄▀
  ██▀▀▀██▀▀▀██
  █▀█▄▄██▄▄█▀█
   ██▀█▄▄█▀██
    ██▄██▄██
     ▀████▀"#;

/// A terminal wordmark. The brand wordmark is vector; this is the pixel
/// representation used only inside the terminal.
pub const WORDMARK: &str = r#"  ██████╗  ███╗   ██╗  ██╗
 ██╔═══██╗ ████╗  ██║  ██║
 ██║   ██║ ██╔██╗ ██║  ██║
 ██║   ██║ ██║╚██╗██║  ██║
 ╚██████╔╝ ██║ ╚████║  ██║
  ╚═════╝  ╚═╝  ╚═══╝  ╚═╝"#;

pub const DESCRIPTOR: &str = "AGENTIC DEVELOPMENT ENVIRONMENT";

pub fn splash() -> String {
    format!("{HANNYA_32}\n\n{WORDMARK}\n")
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn masks_keep_their_grid() {
        assert!(HANNYA_32.lines().count() > 15);
        assert!(HANNYA_16.lines().count() > 7);
        assert!(WORDMARK.contains('█'));
    }
}
