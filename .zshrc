# ~/.zshrc

# ---- History ----
HISTFILE=~/.zsh_history
HISTSIZE=100
SAVEHIST=100
setopt HIST_IGNORE_DUPS
setopt SHARE_HISTORY
setopt APPEND_HISTORY

# ---- Completion ----
autoload -Uz compinit
compinit
zstyle ':completion:*' menu select
zstyle ':completion:*' matcher-list 'm:{a-zA-Z}={A-Za-z}'

# ---- Keybinds ----
bindkey -e   # emacs-style (usa -v si preferís vim keybinds)

# ---- Aliases ----
#alias ls='ls --color=auto'
alias ls='lsd'
alias ll='ls -lah --color=auto'
alias grep='grep --color=auto'
alias vim='nvim'
alias cat='cat'

# ---- Plugins (paquetes de Arch, no framework) ----
source /usr/share/zsh/plugins/zsh-autosuggestions/zsh-autosuggestions.zsh 2>/dev/null
source /usr/share/zsh/plugins/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh 2>/dev/null

# ---- Pywal ----
# Aplica los colores de la terminal en vivo en cada shell nueva
(cat ~/.cache/wal/sequences &)

# ---- Starship prompt ----
eval "$(starship init zsh)"

# ---- Export ----
export PATH="${PATH}:${HOME}/.local/bin/"

export PATH="$HOME/go/bin:$PATH"

export PATH=$PATH:/home/isaak/.spicetify
alias cal='pcal.sh'
