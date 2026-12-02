-- Pandoc Lua filter (LaTeX only): render inline code as \texttt with permitted
-- line breaks after '/', '_', '.' and '-', so long repository paths wrap
-- instead of overflowing the margin. Other output formats are untouched.

local escapes = {
  ["\\"] = "\\textbackslash{}",
  ["#"] = "\\#", ["$"] = "\\$", ["%"] = "\\%", ["&"] = "\\&",
  ["_"] = "\\_", ["{"] = "\\{", ["}"] = "\\}",
  ["~"] = "\\textasciitilde{}", ["^"] = "\\textasciicircum{}",
}
local breakable = { ["/"] = true, ["_"] = true, ["."] = true, ["-"] = true }

function Code(el)
  if not FORMAT:match("latex") then
    return nil
  end
  local out = {}
  for ch in el.text:gmatch(".") do
    out[#out + 1] = escapes[ch] or ch
    if breakable[ch] then
      out[#out + 1] = "\\allowbreak{}"
    end
  end
  return pandoc.RawInline("latex", "\\texttt{" .. table.concat(out) .. "}")
end
