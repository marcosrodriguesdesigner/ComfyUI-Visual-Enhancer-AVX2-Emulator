# Visual Enhancer com Intel SDE no ComfyUI

[English](README.md) · [Workflow de exemplo](workflow.json)

Este nó experimental usa o Intel SDE para executar o Visual Enhancer em um processador sem AVX2 nativo. O ComfyUI continua rodando normalmente. A GPU RTX processa o DLSS.

**Comece com um vídeo de um segundo.** No teste com i7-2600K e RTX 3070 Ti de 8 GB, o modo Quality levou cerca de 110 segundos para ampliar 25 quadros de 448 × 256 para 672 × 384. O MP4 final manteve os 25 quadros e o áudio AAC. Ainda não validamos vídeos longos, outras máquinas ou os demais modos.

## Versão 1.1 · Escolha o workflow

Pesquise **RTX Video 2x | Video - SDE 9.58**. Ligue o Load Video diretamente nele e use a saída video para o Winky ou Save Video.

| Arquivo | Processamento | Downloads adicionais |
| --- | --- | --- |
| [workflow.json](workflow.json) | DLSS Super Resolution original | Apenas a instalação básica |
| [workflow-rtx.json](workflow-rtx.json) | RTX Video Super Resolution 2× em Ultra | Apenas a instalação básica |
| [workflow-rtx-winky.json](workflow-rtx-winky.json) | RTX 2× → Winky Fast 1,5× → MP4, total de 3× | WinkyNet e pesos Fast |

**Para atualizar a versão 1.0**, substitua os arquivos do projeto na mesma pasta de custom_nodes e reinicie o ComfyUI. O identificador do nó DLSS continua igual. Evite duas cópias do mesmo nó. Troque input.mp4 no Load Video pelo seu vídeo.

Os dois nós SDE iniciam o emulador diretamente. Se aparecer o erro de AVX2 no **VE_Connection**, abra um dos workflows acima. Esse conector externo chama o executável original diretamente e a escolha da GPU não ativa a emulação.

### Instalação opcional do Winky

O adaptador de vídeo já está incluído. Baixe **winkynet.py** do [WinkyUpscaler 2 de Luca Castelli](https://github.com/zyromay/WinkyUpscaler-2) e coloque ao lado de `__init__.py` neste projeto. Crie a subpasta **weights** e coloque nela **WinkyUpscaler2-Fast_x4.safetensors**. Confira o [SHA256SUMS](https://github.com/zyromay/WinkyUpscaler-2/blob/main/weights/SHA256SUMS.txt) do autor. Para usar Detailed, baixe também **WinkyUpscaler2-Detailed_x4.safetensors**. Preserve a licença e os avisos do projeto original. Reinicie o ComfyUI.

O Winky usa PyTorch, safetensors e PyAV com libx264 e add_stream_from_template (teste com PyAV 19). Prefira MP4 SDR com taxa de quadros constante e áudio AAC. O nó processa cada quadro separadamente, copia a primeira faixa de áudio e usa a taxa média de quadros. Pode ocorrer cintilação. Taxa variável, HDR e rotação podem sofrer alterações. Mesmo em 1,5× o modelo calcula 4× internamente. Reduza tile se faltar VRAM.

**Teste** · 96 quadros a 24 fps com 4 segundos de áudio. O RTX Ultra ampliou de 256 × 448 para 512 × 896 em 53,6 segundos na máquina de teste. O Winky Fast finalizou em 768 × 1344 com 96 quadros e 4 segundos de áudio. Os 53,6 segundos correspondem apenas à etapa RTX. A falha de encerramento do SDE descrita abaixo também ocorreu com RTX.

## Instalação no Windows de 64 bits

1. Use o ComfyUI com PyAV instalado e uma placa NVIDIA RTX com driver compatível. O teste usou ComfyUI 0.50.0. Se sua CPU já tem AVX2, prefira a [integração nativa](https://github.com/Merserk/ComfyUI-Visual-Enhancer).
2. Baixe o [Visual Enhancer 30.0](https://github.com/Merserk/dlss5-visual-enhancer/releases/tag/v30.0) e o [Intel SDE 9.58 para Windows](https://www.intel.com/content/www/us/en/download/684897/859732/intel-software-development-emulator.html). Confira os termos e os arquivos dos fornecedores. Extraia cada pacote completo, mantendo as subpastas. Confira os caminhos no Explorador do Windows.

~~~text
%LOCALAPPDATA%\Programs\Visual Enhancer\VE_CLI.exe
%LOCALAPPDATA%\Programs\Intel-SDE-9.58-VE\sde.exe
~~~

3. No GitHub, use **Code → Download ZIP**. Extraia a pasta do projeto em **ComfyUI/custom_nodes**. O arquivo `__init__.py` precisa ficar diretamente dentro da pasta do projeto. Evite pastas duplicadas.
4. Reinicie o ComfyUI e arraste **workflow.json** para a tela. Em **Load Video**, troque input.mp4 pelo seu vídeo salvo no disco.

## Como usar

Siga a sequência **Load Video → DLSS Super Resolution | Video - SDE 9.58 → Save Video**. Escolha **quality** para começar. Também há **balanced** e **performance**. Conecte a saída **relatorio** a um visualizador de texto para conferir quadros, resolução, tempo e código de saída.

Se o vídeo veio de outro workflow, salve o MP4 antes de carregá-lo. O nó precisa de um arquivo local. O MP4 temporário e o registro da execução ficam na pasta temporária do ComfyUI. Retire caminhos pessoais antes de compartilhar registros.

## Problemas conhecidos

- **CUDA 208** apareceu com o SDE 10.17 no computador de teste. A versão 9.58 funcionou nessa máquina.
- **Código 3221225477 (0xC0000005)** indica uma falha de acesso à memória. Nos testes, ocorreu ao encerrar o processo após a exportação. A causa continua em aberto. O nó emite um aviso e só aceita esse código quando o programa confirma uma exportação concluída e o arquivo passa nas verificações.
- A verificação decodifica os arquivos e compara quadros, dimensões, proporção, duração e a primeira faixa de áudio. Confira a imagem e a sincronia antes de apagar o original.
- Para desinstalar, feche o ComfyUI e retire a pasta deste nó de custom_nodes. Os programas externos são independentes.

Este projeto distribui apenas o adaptador e o workflow. Os componentes externos seguem os termos dos respectivos fornecedores.

