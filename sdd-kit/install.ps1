<#
.SYNOPSIS
    Wrapper do sdd-kit no contrato comum da STORY-001 (framework mestre).

.DESCRIPTION
    GAP conhecido (herdado, nao introduzido por esta story): o instalador real do
    sdd-kit hoje vive dentro de um repo cliente ("agentes-ia/MRV/scripts/
    sdd-kit-install.ps1"), nao dentro da propria pasta do kit em "Dados
    Compartilhados/sdd-kit/". Este wrapper referencia esse script via
    -WorkspacePath (que ja aceita qualquer clone git, nao so "repos/<nome>" do
    MRV). Se o MRV nao estiver clonado nesta maquina, a instalacao falha --
    migrar o instalador real para dentro do proprio sdd-kit e trabalho futuro,
    fora do escopo desta story.

    "-Forcar" nao tem efeito: o script original resolve drift por hash de forma
    diferente (sobrescreve sempre que o hash difere, sem pausar).
#>
param(
    [Parameter(Mandatory)][string]$Cliente,
    [Parameter(Mandatory)][string]$Path,
    [switch]$WhatIf,
    [switch]$Forcar
)

$DadosCompartilhados = Split-Path $PSScriptRoot -Parent
$AgentesIa = Split-Path $DadosCompartilhados -Parent
$instaladorReal = Join-Path $AgentesIa "MRV\scripts\sdd-kit-install.ps1"

if (-not (Test-Path -LiteralPath $instaladorReal)) {
    throw "sdd-kit: instalador real nao encontrado em '$instaladorReal' (MRV precisa estar clonado nesta maquina). Ver GAP documentado neste wrapper."
}

& $instaladorReal -WorkspacePath $Path -ActivateHooks -WhatIf:$WhatIf
