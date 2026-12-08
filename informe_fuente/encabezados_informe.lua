function header(el)
  local cmd = ({"section", "subsection", "subsubsection"})[el.level]
  local title = pandoc.utils.stringify(el.content)
  local label = el.identifier ~= "" and not el.identifier:match("^seccion%-%d+$") and "\\label{" .. el.identifier .. "}" or ""
  local marker = el.attributes.unir == "true" and "%rmd-unir" or ""
  return pandoc.RawBlock("latex", "\\" .. cmd .. "{" .. title .. "}" .. label .. marker)
end
function blocks(bs)
  local out = pandoc.List()
  local i = 1
  while i <= #bs do
    local b = bs[i]
    if b.t == "RawBlock" and b.text:match("%%rmd%-unir$") and bs[i+1] and bs[i+1].t == "RawBlock" then
      out:insert(pandoc.RawBlock("latex", b.text:gsub("%%rmd%-unir$", "") .. "\n" .. bs[i+1].text))
      i = i + 2
    else out:insert(b); i = i + 1 end
  end
  return out
end
return {{Header=header}, {Blocks=blocks}}
