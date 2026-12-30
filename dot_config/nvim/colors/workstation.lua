
local home = vim.fn.expand("~")

local state = home ..
  "/.local/state/workstation/current-theme"

local palettes = vim.json.decode(
  table.concat(vim.fn.readfile(
    home .. "/.config/workstation/palettes.json"
  ), "\n")
)

local name = "Tokyo Night"

if vim.fn.filereadable(state) == 1 then
  name = vim.fn.readfile(state)[1]
end

local active = home .. "/.config/workstation/active.json"
local c = (vim.fn.filereadable(active) == 1 and vim.json.decode(vim.fn.readfile(active)[1])) or palettes[name] or palettes["Tokyo Night"]

vim.g.colors_name = nil
vim.o.background = c.light and "light" or "dark"
vim.o.termguicolors = true

vim.cmd("highlight clear")
vim.g.colors_name = "workstation"
vim.g.workstation_theme_name = name

local function h(group, fg, bg, bold)
  vim.api.nvim_set_hl(0, group, {
    fg = fg,
    bg = bg,
    bold = bold or false
  })
end

-- Inherit the terminal background in editing panes and their gutters.
h("Normal", c.fg)
h("NormalNC", c.fg)
h("NormalFloat", c.fg, c.surface)
h("FloatBorder", c.accent, c.surface)
h("SignColumn", c.muted)
h("LineNr", c.muted)
h("CursorLineNr", c.accent, nil, true)
h("CursorLine", nil, c.surface)
h("Visual", nil, c.surface)
h("StatusLine", c.fg, c.surface)
h("StatusLineNC", c.muted, c.surface)
h("WinSeparator", c.accent)
h("Pmenu", c.fg, c.surface)
h("PmenuSel", c.bg, c.accent)

h("Comment", c.muted)
h("String", c.green)
h("Number", c.yellow)
h("Boolean", c.yellow)
h("Constant", c.secondary)
h("Function", c.accent)
h("Identifier", c.fg)
h("Statement", c.secondary)
h("Keyword", c.secondary)
h("Type", c.accent)
h("Special", c.yellow)
h("PreProc", c.secondary)
h("Error", c.red)
h("DiagnosticError", c.red)
h("DiagnosticWarn", c.yellow)
h("DiagnosticInfo", c.accent)
h("DiagnosticHint", c.green)
h("Search", c.bg, c.yellow)
h("Title", c.accent, nil, true)
h("SnacksDashboardHeader", c.accent)
h("SnacksDashboardKey", c.secondary)
h("SnacksDashboardDesc", c.fg)
h("SnacksDashboardFooter", c.muted)

local links = {
  ["@comment"] = "Comment",
  ["@string"] = "String",
  ["@number"] = "Number",
  ["@boolean"] = "Boolean",
  ["@function"] = "Function",
  ["@keyword"] = "Keyword",
  ["@type"] = "Type",
  ["@constant"] = "Constant",
  ["@variable"] = "Identifier",
}

for group, target in pairs(links) do
  vim.api.nvim_set_hl(0, group, { link = target })
end
