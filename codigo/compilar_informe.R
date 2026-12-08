# Compila el informe R Markdown desde cualquier directorio.
# Requiere R, rmarkdown, knitr, Pandoc y una distribución LaTeX.
args <- commandArgs(trailingOnly = FALSE)
script <- sub("^--file=", "", args[grepl("^--file=", args)])
if (length(script) != 1L) stop("Ejecute este archivo con Rscript.")
root <- normalizePath(file.path(dirname(script), ".."), winslash = "/", mustWork = TRUE)
if (!requireNamespace("rmarkdown", quietly = TRUE)) stop("Instale el paquete R rmarkdown.")
if (!requireNamespace("knitr", quietly = TRUE)) stop("Instale el paquete R knitr.")
if (.Platform$OS.type == "windows" && !rmarkdown::pandoc_available()) {
  candidates <- c(
    file.path(Sys.getenv("ProgramFiles"), "RStudio/resources/app/bin/quarto/bin/tools"),
    file.path(Sys.getenv("LOCALAPPDATA"), "Programs/RStudio/resources/app/bin/quarto/bin/tools")
  )
  for (candidate in candidates) {
    if (file.exists(file.path(candidate, "pandoc.exe"))) {
      Sys.setenv(RSTUDIO_PANDOC = candidate)
      break
    }
  }
}
if (!rmarkdown::pandoc_available()) stop("Pandoc no está disponible; instale RStudio o Pandoc.")
if (grepl("miktex", Sys.which("pdflatex"), ignore.case = TRUE)) {
  options(tinytex.tlmgr.path = "", tinytex.install_packages = FALSE)
}
input <- file.path(root, "informe_fuente", "informe_indice_final_maule.Rmd")
rmarkdown::render(input, encoding = "UTF-8", clean = TRUE, quiet = FALSE)
