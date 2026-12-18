return {
  { import = "lazyvim.plugins.extras.util.rest" },
  {
    "stevearc/oil.nvim",
    cmd = "Oil",
    opts = { default_file_explorer = false },
    keys = {
      { "<leader>fo", "<cmd>Oil<cr>", desc = "Edit directory" },
    },
  },
}
