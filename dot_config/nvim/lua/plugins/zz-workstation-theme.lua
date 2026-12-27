
local group = vim.api.nvim_create_augroup("WorkstationThemeSync", { clear = true })
local state = vim.fn.expand("~/.local/state/workstation/current-theme")
local palette = vim.fn.expand("~/.config/workstation/active.json")

local function refresh_theme()
  if vim.fn.filereadable(state) ~= 1 or vim.fn.filereadable(palette) ~= 1 then
    return
  end

  local name = vim.fn.readfile(state)[1]
  local colors = table.concat(vim.fn.readfile(palette), "\n")
  if name ~= vim.g.workstation_theme_name or colors ~= vim.g.workstation_palette_data then
    vim.g.workstation_palette_data = colors
    vim.cmd.colorscheme("workstation")
  end
end

vim.api.nvim_create_autocmd({ "FocusGained", "VimResume" }, {
  group = group,
  callback = refresh_theme,
})

-- A focused terminal editor does not reliably receive focus events when the
-- desktop theme changes. Poll the tiny generated palette and update only when
-- its contents actually change.
local timer = (vim.uv or vim.loop).new_timer()
timer:start(750, 750, vim.schedule_wrap(refresh_theme))
vim.api.nvim_create_autocmd("VimLeavePre", {
  group = group,
  once = true,
  callback = function()
    timer:stop()
    timer:close()
  end,
})

return {
  {
    "LazyVim/LazyVim",
    opts = {
      colorscheme = "workstation",
    },
  },
}
