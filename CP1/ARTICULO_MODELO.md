# Artículo base y ficha técnica
**Dettmers, T., Pagnoni, A., Holtzman, A., & Zettlemoyer, L. (2023). QLoRA: Efficient Finetuning of Quantized LLMs. Advances in Neural Information Processing Systems, 36.** https://arxiv.org/abs/2305.14314
[Publicación original](https://papers.neurips.cc/paper_files/paper/2023/hash/1feb87871436031bdc0f2beaa62a049b-Abstract-Conference.html).

El artículo investiga la reducción de memoria durante el ajuste. Congela la base cuantizada y aprende una actualización de bajo rango ΔW=(α/r)BA. NF4 reduce el almacenamiento; doble cuantización reduce el coste de escalas; optimizadores paginados administran memoria GPU. Los autores reportan ajuste de 65B en una GPU de 48 GB, no en CPU Windows. Las pruebas de instrucciones y chat no acreditan seguridad o fidelidad hospitalaria.
Apéndice D.2, figura 5: q/v solos no igualan ajuste completo en el experimento LLaMA-7B/Alpaca; adaptar más capas fue relevante. D.4 estudia pérdida solo sobre respuesta. Nuestra configuración q/v, r=8, FP32 CPU y AdamW no reproduce el rank 64 ni todas las capas lineales del artículo. Es piloto de viabilidad. Si la validación evidencia insuficiencia, se decide una configuración alternativa antes de evaluar prueba. No extrapolar los resultados originales.

## Modelo y origen
| Campo | Valor verificado documentalmente |
|---|---|
| Identificador | Qwen/Qwen2.5-1.5B-Instruct |
| Licencia | Apache-2.0 |
| Arquitectura | Qwen2ForCausalLM |
| Parámetros declarados | 1.54B |
| Capas / dimensión oculta | 28 / 1536 |
| Cabezas de atención / KV | 12 / 2 |
| Dimensión por cabeza | 128 |
| Tarea original | Generación autoregresiva, instrucciones |
| Pesos | https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct |
| Config | https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct/blob/main/config.json |
| Revisión y huella | Registradas durante el piloto; ver evidencia/piloto_qlora.json |

Estimación q_proj: 1536→1536; v_proj: 1536→256. Parámetros LoRA: 28×8×(1536+1536+1536+256)=1,089,536 (aprox. 0.071% de 1.54B). Recuento confirmado durante el piloto: 1 089 536 parámetros entrenables.
Qwen fue elegido por tamaño, licencia y correspondencia metodológica, no por superioridad demostrada. Si cambia el método o modelo, comunicar al docente antes de comprometer resultados.
RAG: Lewis et al. (2020), https://arxiv.org/abs/2005.11401 ; BGE-M3 https://huggingface.co/BAAI/bge-m3 ; CPU bitsandbytes https://huggingface.co/docs/bitsandbytes/v0.48.2/installation ; alternativa LoRA Hu et al. (2022), https://arxiv.org/abs/2106.09685 .
