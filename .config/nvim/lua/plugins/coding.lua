return {

  {
    "chrisgrieser/nvim-chainsaw",
    event = "VeryLazy",
    keys = {
      {
        "<leader>dv",
        function()
          print("Chainsaw")
          require("chainsaw").variableLog()
        end,
        desc = "Debug variable",
      },
    },
    opts = {}, -- required even if left empty
  },
}
