# Chat provider discovery

_Run: 2026-12-27 11:05 UTC · 167s_

**10 usable registry entries** of 10 (plus Gemini web).

## Changes

- kilo: models -> ['kilo-auto/small', 'minimax/minimax-m3:free', 'poolside/laguna-s-2.1:free', 'google/gemma-4-26b-a4b-it:free', 'nvidia/nemotron-3-super-120b-a12b:free', 'nvidia/nemotron-3-ultra-550b-a55b:free']
- zen: active -> busy
- ovh: models -> ['Qwen3.8-27B', 'gpt-oss-120b', 'qwen3.6-35b-a3b', 'gpt-oss-20b']
- llm7: active -> busy
- kilo: added models ['liquid/lfm-3-1.7b:free', '~recursive/flint-latest:free']
- NEW pollinations (text-get): ['openai']
- NEW echo (openai-chat): ['echo']
- new candidate evroc (https://models.think.evroc.com/v1)
- new candidate cline-pass (https://api.cline.bot/api/v1)
- new candidate paraloncloud (https://paraloncloud.com/v1)
- new candidate hostinger-router (https://router.hostinger.com/v1)
- new candidate inferall (https://api.inferall.ai/v1)
- new candidate qiniu-ai (https://api.qnaigc.com/v1)
- new candidate munito (https://api.munito.ai/inference/v1)
- new candidate kimi-code-plan-global (https://api.kimi.ai/coding/v1)
- new candidate above (https://api.above.dev/v1)
- new candidate zai-coding-plan (https://api.z.ai/api/coding/paas/v4)
- new candidate gisoo (https://gisoo.pro/api/v1)
- new candidate minimax-cn-coding-plan (https://api.minimax.cn/anthropic/v1)
- new candidate zenmux (https://zenmux.ai/api/v1)
- new candidate zhipuai-coding-plan (https://open.bigmodel.cn/api/coding/paas/v4)
- new candidate aipg (https://api.aipowergrid.io/v1)
- new candidate nova (https://api.nova.amazon.com/v1)
- new candidate modelis (https://modelishub.com/v1)
- new candidate powerspring (https://api.powerspring.eu/v1)
- new candidate model-oracle-ai (https://api.modeloracle.com/api/v1)
- new candidate llmgateway (https://api.llmgateway.io/v1)
- … and 255 more new candidates

## Registry health

| Entry | Adapter | Status | Verified models | Last error |
|---|---|---|---|---|
| kilo | openai-chat | active | kilo-auto/small |  |
| zen | openai-chat | busy | — | big-pickle: zen is rate limited (429) |
| ovh | openai-chat | active | Qwen3.8-27B |  |
| llm7 | openai-chat | busy | — | minimax-m2.7: llm7 HTTP 400: {"error":{"message":"Model 'minimax-m2.7' is currently unavailable.","type":"inva |
| openrouter | openai-chat | active | no OPENROUTER_API_KEY secret |  |
| groq | openai-chat | active | no GROQ_API_KEY secret |  |
| cloudflare | openai-chat | active | no CLOUDFLARE_API_TOKEN secret |  |
| mistral | openai-chat | active | no MISTRAL_API_KEY secret |  |

## Candidates (317 scanned)

- **kilo** (openai-chat): liquid/lfm-3-1.7b:free, ~recursive/flint-latest:free, recursive/flint-v1.1:free
- **ovh** (openai-chat): Qwen3.8-27B
- **pollinations** (text-get): openai
- **echo** (openai-chat): echo

**Need a key (283):** openrouter (`OPENROUTER_API_KEY`), aimlapi (`AIMLAPI_KEY`), llm7, zen, huggingface (`HF_TOKEN`), groq (`GROQ_API_KEY`), cerebras (`CEREBRAS_API_KEY`), sambanova (`SAMBANOVA_API_KEY`), nvidia (`NVIDIA_API_KEY`), together (`TOGETHER_API_KEY`), deepinfra (`DEEPINFRA_API_KEY`), fireworks (`FIREWORKS_API_KEY`), novita (`NOVITA_API_KEY`), hyperbolic (`HYPERBOLIC_API_KEY`), nebius (`NEBIUS_API_KEY`), chutes (`CHUTES_API_KEY`), mistral (`MISTRAL_API_KEY`), cohere (`COHERE_API_KEY`), upstage (`UPSTAGE_API_KEY`), inception (`INCEPTION_API_KEY`), perplexity (`PERPLEXITY_API_KEY`), xai (`XAI_API_KEY`), deepseek (`DEEPSEEK_API_KEY`), moonshot (`MOONSHOT_API_KEY`), dashscope (`DASHSCOPE_API_KEY`), zhipu (`ZHIPU_API_KEY`), siliconflow (`SILICONFLOW_API_KEY`), siliconflow-cn (`SILICONFLOW_API_KEY`), minimax (`MINIMAX_API_KEY`), stepfun (`STEPFUN_API_KEY`), volcengine (`ARK_API_KEY`), qianfan (`QIANFAN_API_KEY`), hunyuan (`HUNYUAN_API_KEY`), aihubmix (`AIHUBMIX_API_KEY`), ollama-cloud (`OLLAMA_API_KEY`), anthropic (`ANTHROPIC_API_KEY`), google (`GEMINI_API_KEY`), openai (`OPENAI_API_KEY`), evroc (`EVROC_API_KEY`), cline-pass (`CLINE_API_KEY`), paraloncloud (`PARALONCLOUD_API_KEY`), hostinger-router (`HOSTINGER_ROUTER_API_KEY`), inferall (`INFERALL_API_KEY`), qiniu-ai (`QINIU_API_KEY`), munito (`MUNITO_API_KEY`), kimi-code-plan-global (`KIMI_API_KEY`), above (`ABOVE_API_KEY`), zai-coding-plan (`ZHIPU_API_KEY`), gisoo (`GISOO_API_KEY`), minimax-cn-coding-plan (`MINIMAX_API_KEY`), zenmux (`ZENMUX_API_KEY`), zhipuai-coding-plan (`ZHIPU_API_KEY`), aipg (`AIPG_API_KEY`), modelis (`MODELIS_API_KEY`), powerspring (`POWERSPRING_API_KEY`), model-oracle-ai (`MODEL_ORACLE_API_KEY`), llmgateway (`LLMGATEWAY_API_KEY`), isoquant (`ISOQUANT_API_KEY`), gnani (`GNANI_API_KEY`), jalapeno (`JALAPENO_API_KEY`), graphn (`GRAPHN_API_KEY`), hubris (`HUBRIS_API_KEY`), zerogpu (`ZEROGPU_API_KEY`), steadyrouter (`STEADYROUTER_API_KEY`), saygm (`SAYGM_API_KEY`), anonrouter (`ANONROUTER_API_KEY`), uplinkswitch (`UPLINKSWITCH_API_KEY`), lyceum (`LYCEUM_API_KEY`), trustedrouter (`TRUSTEDROUTER_API_KEY`), arcee (`ARCEE_API_KEY`), stepfun-ai-step-plan (`STEPFUN_API_KEY`), ofox (`OFOX_API_KEY`), vultr (`VULTR_API_KEY`), inference-coop (`INFERENCE_COOP_API_KEY`), fastrouter (`FASTROUTER_API_KEY`), tencent-coding-plan (`TENCENT_CODING_PLAN_API_KEY`), infer (`INFER_API_KEY`), xiaomi (`XIAOMI_API_KEY`), humain (`HUMAIN_API_KEY`), outerlabs (`OUTERLABS_API_KEY`), aiand (`AIAND_API_KEY`), nan (`NAN_API_KEY`), abacus (`ABACUS_API_KEY`), cloudferro-sherlock (`CLOUDFERRO_SHERLOCK_API_KEY`), lucidquery (`LUCIDQUERY_API_KEY`), openreason (`OPENREASON_API_KEY`), gmicloud (`GMICLOUD_API_KEY`), tensorx (`TENSORX_API_KEY`), opper (`OPPER_API_KEY`), teamorouter (`TEAMOROUTER_API_KEY`), scaleway (`SCALEWAY_API_KEY`), aixy (`AIXY_API_KEY`), moonshotai-cn (`MOONSHOT_API_KEY`), requesty (`REQUESTY_API_KEY`), wafer-ai (`WAFER_API_KEY`), llmtr (`LLMTR_API_KEY`), aistupidlevel (`AISTUPIDLEVEL_API_KEY`), crossmodel (`CROSSMODEL_API_KEY`), boundless (`BOUNDLESS_API_KEY`), tokenlab (`TOKENLAB_API_KEY`), greenpt (`GREENPT_API_KEY`), bailing (`BAILING_API_TOKEN`), meragpt (`MERAGPT_API_KEY`), tokenwatt (`TOKENWATT_API_KEY`), toapis (`TOAPIS_API_KEY`), phase (`PHASE_API_KEY`), orcarouter (`ORCAROUTER_API_KEY`), moneo (`MONEO_API_KEY`), friendli (`FRIENDLI_TOKEN`), tencent-token-plan-intl (`TENCENT_TOKEN_PLAN_API_KEY`), ezkielyna (`EZKIELYNA_API_KEY`), iteracompute (`ITERACOMPUTE_API_KEY`), morph (`MORPH_API_KEY`), helicone (`HELICONE_API_KEY`), rayline (`RAYLINE_API_KEY`), augure (`AUGURE_API_KEY`), wallaby (`WALLABY_API_KEY`), nokeep (`NOKEEP_API_KEY`), kitani (`KITANI_API_KEY`), xiaomi-token-plan-sgp (`XIAOMI_API_KEY`), stepping-stone (`STONEY_API_KEY`), synthorai (`SYNTHORAI_API_KEY`), perplexity-agent (`PERPLEXITY_API_KEY`), pendra (`PENDRA_API_KEY`), merge-gateway (`MERGE_GATEWAY_API_KEY`), umans-ai-coding-plan (`UMANS_AI_CODING_PLAN_API_KEY`), trustedtokens (`TRUSTEDTOKENS_API_KEY`), commandcode (`CMD_API_KEY`), subq (`SUBQ_API_KEY`), adaption (`ADAPTION_API_KEY`), routing-run (`ROUTING_RUN_API_KEY`), auriko (`AURIKO_API_KEY`), watt (`WATT_API_KEY`), aki-io (`AKI_IO_API_KEY`), fiftyx (`FIFTYX_API_KEY`), adzuki (`ADZUKI_API_KEY`), xxapi (`XXAPI_API_KEY`), primalabs (`PRIMALABS_API_KEY`), reflection (`REFLECTION_API_KEY`), claudinio (`CLAUDINIO_API_KEY`), teapot-router (`TEAPOT_ROUTER_API_KEY`), proxystacks (`RELAY_API_KEY`), engy (`ENGY_API_KEY`), minimax-coding-plan (`MINIMAX_API_KEY`), verda (`VERDA_INFERENCE_API_KEY`), cheapllm (`CHEAPLLM_API_KEY`), alibaba-coding-plan-cn (`ALIBABA_CODING_PLAN_API_KEY`), modular (`MODULAR_API_KEY`), sandbase (`SANDBASE_API_KEY`), subconscious (`SUBCONSCIOUS_API_KEY`), poolside (`POOLSIDE_API_KEY`), nano-gpt (`NANO_GPT_API_KEY`), entrim (`ENTRIM_API_KEY`), tokenharbor (`TOKENHARBOR_API_KEY`), xiaomi-token-plan-ams (`XIAOMI_API_KEY`), xpersona (`XPERSONA_API_KEY`), lowrouter (`LOWROUTER_API_KEY`), coralbricks (`CORAL_API_KEY`), frogbot (`FROGBOT_API_KEY`), alibaba-token-plan-cn (`ALIBABA_TOKEN_PLAN_API_KEY`), blueclaw (`BLUECLAW_API_KEY`), sagg (`SAGG_API_KEY`), vancine (`VANCINE_API_KEY`), unrestricted (`UNRESTRICTED_API_KEY`), mixlayer (`MIXLAYER_API_KEY`), tokenrouter (`TOKENROUTER_API_KEY`), berget (`BERGET_API_KEY`), cortecs (`CORTECS_API_KEY`), scx-ai (`SCX_API_KEY`), abliteration-ai (`ABLIT_KEY`), korouter (`KOROUTER_API_KEY`), the-grid-ai (`THEGRID_API_KEY`), superbot-gg (`SUPERBOT_API_KEY`), ebcloud (`EBCLOUD_API_KEY`), unorouter (`UNOROUTER_API_KEY`), stepfun-ai (`STEPFUN_API_KEY`), kimchi (`KIMCHI_API_KEY`), alibaba-cn (`DASHSCOPE_API_KEY`), melious (`MELIOUS_API_KEY`), stepfun-step-plan (`STEPFUN_API_KEY`), inco (`INCO_API_KEY`), kunavo (`KUNAVO_API_KEY`), bothub (`BOTHUB_API_KEY`), impossibl (`IMPOSSIBL_API_KEY`), hetzner (`HETZNER_API_KEY`), pareto (`PARETO_API_KEY`), byteplus (`BYTEPLUS_API_KEY`), lithosai (`LITHOSAI_API_KEY`), inferris (`INFERRIS_API_KEY`), ai-router (`AI_ROUTER_API_KEY`), sakana (`SAKANA_API_KEY`), regolo-ai (`REGOLO_API_KEY`), agentrouter (`AGENTROUTER_API_KEY`), pioneer (`PIONEER_API_KEY`), moark (`MOARK_API_KEY`), standardcompute (`STANDARDCOMPUTE_API_KEY`), keln (`KELN_API_KEY`), novita-ai (`NOVITA_API_KEY`), zeldoc (`ZELDOC_API_KEY`), sokkan (`SOKKAN_API_KEY`), cheapest-token (`CHEAPEST_TOKEN_API_KEY`), jzstoken (`JZSTOKEN_API_KEY`), refuseless (`REFUSELESS_API_KEY`), zai (`ZHIPU_API_KEY`), sparrowcodes (`SPARROWCODES_API_KEY`), phala (`PHALA_AI_API_KEY`), zenifra (`ZENIFRA_AI_API_KEY`), wandb (`WANDB_API_KEY`), inferx (`INFERX_API_KEY`), sarvam (`SARVAM_API_KEY`), oathbreaker (`OATHBREAKER_API_KEY`), fortytwo (`FORTYTWO_API_KEY`), jiekou (`JIEKOU_API_KEY`), wally (`WALLY_API_KEY`), agnes (`AGNES_API_KEY`), runcrate (`RUNCRATE_API_KEY`), stackit (`STACKIT_API_KEY`), dinference (`DINFERENCE_API_KEY`), zro (`ZRO_API_KEY`), tencent-token-plan (`TENCENT_TOKEN_PLAN_API_KEY`), xiaomi-token-plan-cn (`XIAOMI_API_KEY`), anyapi (`ANYAPI_API_KEY`), aigrow (`AIGROW_API_KEY`), therouter (`THEROUTER_API_KEY`), prime (`PRIME_API_KEY`), kimi-code-plan-cn (`KIMI_API_KEY`), neuralwatt (`NEURALWATT_API_KEY`), sensenova (`SENSENOVA_API_KEY`), ambient (`AMBIENT_API_KEY`), tokengo (`TOKENGO_API_KEY`), obscurify (`OBSCURIFY_API_KEY`), inferenceapis (`INFERENCEAPIS_API_KEY`), apiko (`APIKO_API_KEY`), tenstorrent (`TENSTORRENT_API_KEY`), tinfoil (`TINFOIL_API_KEY`), unbiased (`UNBIASED_API_KEY`), doubleword (`DOUBLEWORD_API_KEY`), kosmik (`KOSMIK_API_KEY`), digitalocean (`DIGITALOCEAN_ACCESS_TOKEN`), joingonka (`JOINGONKA_API_KEY`), volcengine-coding-plan (`ARK_CODING_PLAN_API_KEY`), hyper (`HYPER_API_KEY`), uncensuredai (`UNCENSURED_API_KEY`), munito-eu (`MUNITO_API_KEY`), abliteratedllm (`ABLITERATEDLLM_API_KEY`), vivgrid (`VIVGRID_API_KEY`), ruapi (`RUAPI_API_KEY`), hopper (`HOPPER_API_KEY`), crusoe (`CRUSOE_API_KEY`), meta (`META_MODEL_API_KEY`), inceptron (`INCEPTRON_API_KEY`), empiriolabs (`EMPIRIOLABS_API_KEY`), amd (`AMD_API_KEY`), concentrate (`CONCENTRATE_API_KEY`), amd-tokenlab (`AMD_TOKENLAB_API_KEY`), dothoosh (`DOTHOOSH_API_KEY`), bumo (`BUMO_API_KEY`), freemodel (`FREEMODEL_API_KEY`), tokenify (`TOKENIFY_API_KEY`), 302ai, synthetic (`SYNTHETIC_API_KEY`), hpc-ai (`HPC_AI_API_KEY`), modelscope (`MODELSCOPE_API_KEY`), bee (`BEE_API_KEY`), cheapaimodel (`CHEAPAIMODEL_API_KEY`), baseten (`BASETEN_API_KEY`), klavo (`KLAVO_API_KEY`), inference (`INFERENCE_API_KEY`), nearai (`NEARAI_API_KEY`), logits (`LOGITS_API_KEY`), alibaba-token-plan (`ALIBABA_TOKEN_PLAN_API_KEY`), qihang-ai (`QIHANG_API_KEY`), modal (`MODAL_PROXY_TOKEN`), respan (`RESPAN_API_KEY`), alibaba-coding-plan (`ALIBABA_CODING_PLAN_API_KEY`), liquid (`LIQUID_API_KEY`), meganova (`MEGANOVA_API_KEY`), kenari (`KENARI_API_KEY`), longcat (`LONGCAT_API_KEY`), klokintegration (`KLOKINTEGRATION_API_KEY`), cloudcode (`CLOUDCODE_API_KEY`), tencent-tokenhub (`TENCENT_TOKENHUB_API_KEY`), io-net (`IOINTELLIGENCE_API_KEY`)

**No preset fits (14), draftable with --draft-unknown:** lingyi, nova, kuae-cloud-coding-plan, oci, infersia, runinfra, cedarllm, huawei-maas, infomaniak, scnet-token-plan, daoxe, cloudflare-workers-ai, github-copilot, thinkingmachines

## Drafts

- lingyi: no documentation URL
- nova: drafting failed: no JSON object
- kuae-cloud-coding-plan: drafting failed: no JSON object
- oci: drafting failed: Expecting ':' delimiter: line 1 column 18 (char 17)
- infersia: draft failed its live test: infersia HTTP 503: 
