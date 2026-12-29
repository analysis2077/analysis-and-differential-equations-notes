% Independently compilable lecture notes with a Shanhaijing cover.
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{ba-course}[2026/12/27 v1.0.0 Shanhaijing Module]
\RequirePackage{kvoptions}
\RequirePackage{etoolbox}

\newcommand{\BAVersion}{v1.0.0}
\newcommand{\BAReleaseDate}{2026/12/27}

\SetupKeyvalOptions{family=BACourse,prefix=BA@opt@}
\DeclareStringOption[en]{lang}
\DeclareStringOption[shanhaijing]{theme}
\DeclareStringOption[normal]{flavor}
\DeclareBoolOption[true]{solutions}
\DeclareComplementaryOption{nosolutions}{solutions}
\DeclareBoolOption[false]{draft}
\DeclareBoolOption[true]{ornaments}

\ProcessKeyvalOptions*\relax

\newif\ifBASolutions
\ifBA@opt@solutions\BASolutionstrue\else\BASolutionsfalse\fi

\newif\ifBADraftMode
\ifBA@opt@draft\BADraftModetrue\else\BADraftModefalse\fi

\newcommand{\BAFlavorMode}{\BA@opt@flavor}
\newcommand{\BALanguageMode}{\BA@opt@lang}
\newcommand{\BADefaultTheme}{\BA@opt@theme}

% Artwork is active in normal/heavy flavor and disabled in draft/light mode.
% The visual modules call this small hook instead of testing files directly.
\newcommand{\BAIfArtworkTF}[2]{%
  \ifBADraftMode
    #2%
  \else
    \ifdefstring{\BA@opt@flavor}{light}{#2}{#1}%
  \fi
}

% -----------------------------------------------------------------------------
% Base class
% -----------------------------------------------------------------------------
\LoadClass[11pt,openany]{book}

% The class is intentionally open-any.  Match the front/main/back-matter
% transitions to that policy so switching from Roman to Arabic numbering does
% not create a decorated blank verso page.
\renewcommand{\frontmatter}{\clearpage\@mainmatterfalse\pagenumbering{roman}}
\renewcommand{\mainmatter}{\clearpage\@mainmattertrue\pagenumbering{arabic}}
\renewcommand{\backmatter}{\clearpage\@mainmatterfalse}

% -----------------------------------------------------------------------------
% Required core packages
% -----------------------------------------------------------------------------
\RequirePackage[a4paper,left=28mm,right=28mm,top=28mm,bottom=30mm]{geometry}
\ifdefstring{\BA@opt@lang}{zh}{\RequirePackage[UTF8,scheme=plain,heading=false]{ctex}}{}
\RequirePackage{xcolor}
\RequirePackage{amsmath,amssymb,amsthm,mathtools}
\RequirePackage{graphicx}
\RequirePackage{tikz}
\RequirePackage[most]{tcolorbox}
\RequirePackage{enumitem}
\RequirePackage{titlesec}
\RequirePackage{fancyhdr}
\RequirePackage{array,tabularx,booktabs,colortbl}

% -----------------------------------------------------------------------------
% Colour layer and v1.1 semantic eight-theme theme foundation
% -----------------------------------------------------------------------------
\RequirePackage{config/ba-colors}
\RequirePackage{config/ba-themes}
\edef\BA@DefaultThemeName{\BA@opt@theme}
\expandafter\BATheme\expandafter{\BA@DefaultThemeName}

% -----------------------------------------------------------------------------
% Basic book behaviour
% -----------------------------------------------------------------------------
\setcounter{secnumdepth}{3}
% The course contents stop at Section.
% Subsections remain numbered in the body but never enter the contents.
\setcounter{tocdepth}{1}
\numberwithin{equation}{chapter}
\raggedbottom

\renewcommand{\chaptermark}[1]{\markboth{\thechapter\quad #1}{}}
\renewcommand{\sectionmark}[1]{\markright{\thesection\quad #1}}

% -----------------------------------------------------------------------------
% Title colour system: simple themed titles for ordinary body pages.
% -----------------------------------------------------------------------------
\titleformat{\chapter}[display]
  {\normalfont\huge\bfseries\color{BAThemeDark}}
  {\color{BAThemePrimary}\Large\chaptertitlename\ \thechapter}
  {0.8ex}
  {{\color{BAThemeLine}\titlerule[0.7pt]}\vspace{1.2ex}}
  [\vspace{1.2ex}{\color{BAThemeLine}\titlerule[0.45pt]}]

\titleformat{name=\chapter,numberless}[display]
  {\normalfont\huge\bfseries\color{BAThemeDark}}
  {}
  {0pt}
  {{\color{BAThemeLine}\titlerule[0.7pt]}\vspace{1.2ex}}
  [\vspace{1.2ex}{\color{BAThemeLine}\titlerule[0.45pt]}]

\titleformat{\section}
  {\normalfont\Large\bfseries\color{BAThemeSecondary}}
  {\textcolor{BAThemePrimary}{\thesection}}
  {0.75em}
  {}

\titleformat{\subsection}
  {\normalfont\large\bfseries\color{BAThemeSecondary!85!black}}
  {\textcolor{BAThemePrimary}{\thesubsection}}
  {0.75em}
  {}

\titlespacing*{\chapter}{0pt}{-0.5ex}{2.2ex}
\titlespacing*{\section}{0pt}{2.0ex plus 0.5ex minus 0.2ex}{0.9ex}
\titlespacing*{\subsection}{0pt}{1.6ex plus 0.4ex minus 0.2ex}{0.7ex}

% -----------------------------------------------------------------------------
% Lists: blue bullets, compact spacing, no oversized decoration.
% -----------------------------------------------------------------------------
\setlist[itemize]{leftmargin=*,topsep=0.35em,itemsep=0.15em}
\setlist[itemize,1]{label=\textcolor{BAThemePrimary}{\scriptsize$\blacktriangleright$}}
\setlist[itemize,2]{label=\textcolor{BAThemeSecondary}{\scriptsize$\circ$}}
\setlist[enumerate]{leftmargin=*,topsep=0.35em,itemsep=0.15em,label=\textcolor{BAThemePrimary}{\arabic*.}}

% -----------------------------------------------------------------------------
% Tables: subtle blue fine rules for ordinary tables and booktabs.
% -----------------------------------------------------------------------------
\arrayrulecolor{BAThemeLine}
\setlength{\arrayrulewidth}{0.45pt}
\setlength{\heavyrulewidth}{0.08em}
\setlength{\lightrulewidth}{0.045em}
\setlength{\cmidrulewidth}{0.035em}
\newcommand{\BATableRuleColor}{\arrayrulecolor{BAThemeLine}}
\newcolumntype{Y}{>{\raggedright\arraybackslash}X}

% -----------------------------------------------------------------------------
% Hyperlinks: must be loaded before cleveref/theorem names.
% -----------------------------------------------------------------------------
\RequirePackage{hyperref}
% Keep the target on the heading's first line across automatic page breaks.
\ifdefined\MakeLinkTarget
  \renewcommand*{\ttl@Hy@refstepcounter}[1]{%
    \LinkTargetOff\refstepcounter{#1}\LinkTargetOn
    \def\ttl@Hy@saveanchor{\AddToHookNext{para/begin}{\MakeLinkTarget{#1}}}%
  }
\fi
\hypersetup{
  colorlinks=true,bookmarksnumbered=true,bookmarksopen=true,bookmarksopenlevel=0,
  linkcolor=BAThemeSecondary,
  citecolor=BAThemeSecondary,
  urlcolor=BAThemePrimary!75!black,
  filecolor=BAThemeSecondary,
  pdfcreator={LaTeX with ba-course.cls v1.0.0},
  pdfproducer={XeLaTeX}
}

% -----------------------------------------------------------------------------
% Lecture notes use a single global table of contents.
\RequirePackage{config/ba-chapters}
\RequirePackage{config/ba-headerfooter}
\RequirePackage{config/ba-contents}
\RequirePackage{config/ba-archive}
\RequirePackage{config/ba-readingguide}
\RequirePackage{config/ba-theorems}

% Only the generic ornament reads the active id, at the start of each box.
% The eight named styles are always available together, even in a single course.
\newcommand*{\BAOB@theme}{\BA@ThemeId}
\ifBA@opt@ornaments
  \RequirePackage{ba-ornament-boxes}
\fi
\newif\ifBAExamples
\BAExamplestrue
% Cover position is the fraction of surplus image height placed above the trim.
\providecommand{\BACoverPosition}{0}

\endinput
