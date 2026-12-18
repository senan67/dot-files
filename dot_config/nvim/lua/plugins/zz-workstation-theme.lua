
vim.api.nvim_create_autocmd({ "FocusGained", "VimResume" }, {
  group = vim.api.nvim_create_augroup(
    "WorkstationThemeSync", { clear = true }
  ),

  callback = function()
    local path = vim.fn.expand(
      "~/.local/state/workstation/current-theme"
    )

    if vim.fn.filereadable(path) == 1 then
      local name = vim.fn.readfile(path)[1]

      local palette = vim.fn.expand("~/.config/workstation/active.json")
      local stamp = vim.fn.getftime(palette)
      if name ~= vim.g.workstation_theme_name or stamp ~= vim.g.workstation_palette_stamp then
        vim.g.workstation_palette_stamp = stamp
        vim.cmd.colorscheme("workstation")
      end
    end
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
