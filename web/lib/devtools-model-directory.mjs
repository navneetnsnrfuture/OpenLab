/** Curated primary-source references, not fetched data, model downloads or compatibility claims. */
const entries=[
  {id:"llama",name:"Llama",category:"model",provider:"Meta",source_url:"https://github.com/meta-llama/llama-models",
   purpose:"Language-model family and reference model utilities.",
   memory_note:"Choose the exact model/checkpoint and review its license, parameter count, precision, context and runtime requirements.",
   cost_note:"Check model access conditions and your actual compute, storage and inference workload; no current price supplied."},
  {id:"gemma",name:"Gemma",category:"model",provider:"Google",source_url:"https://gemma.ai/",
   purpose:"Open-model documentation covering model variants and local/runtime guidance.",
   memory_note:"Variant, modality, context and quantization affect actual memory; use the corresponding official model card.",
   cost_note:"Read the applicable model terms; hardware time, storage and serving costs are separate."},
  {id:"qwen3",name:"Qwen3",category:"model",provider:"Qwen team",source_url:"https://github.com/QwenLM/Qwen3",
   purpose:"Language models with multiple checkpoints and reasoning-oriented variants.",
   memory_note:"For mixture-of-experts variants, total stored parameters and active parameters differ; neither alone establishes runtime fit.",
   cost_note:"Compare the selected local runtime or authorized hosted rate; no automatic price lookup."},
  {id:"phi3-mini",name:"Phi-3 Mini 4K Instruct",category:"model",provider:"Microsoft",source_url:"https://huggingface.co/microsoft/Phi-3-mini-4k-instruct",
   purpose:"Specific instruction-tuned language-model checkpoint with a publisher model card.",
   memory_note:"Check target precision, model format and runtime backend; the checkpoint documentation is not a guarantee of device compatibility.",
   cost_note:"Evaluate measured CPU/GPU runtime, storage and serving overhead; no recommended purchase."},
  {id:"deepseek-r1",name:"DeepSeek-R1",category:"model",provider:"DeepSeek",source_url:"https://github.com/deepseek-ai/DeepSeek-R1",
   purpose:"Reasoning-model family and associated checkpoint information.",
   memory_note:"Original and distilled variants differ materially; inspect the exact checkpoint and total weights before estimating memory.",
   cost_note:"Use your actual inference token/runtime profile and selected hosting conditions."},
  {id:"mistral",name:"Mistral model directory",category:"model",provider:"Mistral AI",source_url:"https://docs.mistral.ai/models/",
   purpose:"Publisher documentation for language, coding, embedding and related models.",
   memory_note:"Open weight access and hosted-only availability vary by exact model; check model card and runtime requirements.",
   cost_note:"Review official model-specific rates and terms when choosing, rather than assuming one rate for a family."},
  {id:"granite33",name:"Granite 3.3 language models",category:"model",provider:"IBM",source_url:"https://github.com/ibm-granite/granite-3.3-language-models",
   purpose:"Specific language-model release repository and checkpoint guidance.",
   memory_note:"Evaluate chosen model size, context length, quantization and runtime; no fit test has been performed.",
   cost_note:"Compare actual serving footprint and compute cost under your workload; no static live quote."},
  {id:"openai-models",name:"OpenAI API model directory",category:"hosted",provider:"OpenAI",source_url:"https://developers.openai.com/api/docs/models",
   purpose:"Official hosted API model documentation and capability/selection references.",
   memory_note:"Hosted model specifications do not establish a downloadable local checkpoint or user-owned GPU requirement.",
   cost_note:"Verify current chosen SKU and applicable rate, modalities, caching, account limits and usage terms in official docs."},
  {id:"claude-models",name:"Claude model overview",category:"hosted",provider:"Anthropic",source_url:"https://platform.claude.com/docs/en/models/overview",
   purpose:"Official hosted model overview and model selection documentation.",
   memory_note:"Hosted service capabilities are not evidence of available local weights or a local VRAM requirement.",
   cost_note:"Check current model/service rates, input/output and cache billing, account eligibility and region."},
  {id:"a100",name:"NVIDIA A100",category:"gpu",provider:"NVIDIA",source_url:"https://www.nvidia.com/en-us/data-center/a100/",
   purpose:"Data-center GPU family for accelerated workloads.",
   memory_note:"Consult exact A100 variant, memory capacity, partitioning and framework support; usable memory is workload dependent.",
   cost_note:"No rental rate or purchase price is assumed; review complete host, region, network and minimum billing."},
  {id:"h100",name:"NVIDIA H100",category:"gpu",provider:"NVIDIA",source_url:"https://www.nvidia.com/en-us/data-center/h100/",
   purpose:"Data-center accelerator family with multiple configurations.",
   memory_note:"SXM, PCIe and other configurations differ; verify assigned memory, interconnect, software and model backend.",
   cost_note:"Provider instance price includes more than the GPU; measure utilization and compare actual all-in charges."},
  {id:"mi300x",name:"AMD Instinct MI300X",category:"gpu",provider:"AMD",source_url:"https://www.amd.com/en/products/accelerators/instinct/mi300/mi300x.html",
   purpose:"Data-center accelerator reference for GPU compute workloads.",
   memory_note:"Check exact platform, ROCm and framework/kernel compatibility; advertised hardware memory does not prove model fit.",
   cost_note:"Verify actual host configuration, terms, region, storage and workload performance before comparing rates."},
  {id:"rtx30-laptop",name:"GeForce RTX 30-series Laptop GPUs",category:"gpu",provider:"NVIDIA",source_url:"https://www.nvidia.com/en-us/geforce/laptops/30-series/",
   purpose:"Consumer laptop graphics family, potentially suitable for selected local accelerated workloads.",
   memory_note:"Check the exact laptop GPU, driver, available VRAM, system RAM, power limits and cooling; do not extrapolate desktop specifications.",
   cost_note:"Measure whole-system wall power and runtime in the personal-cloud planner; no inference speed or cost is guaranteed."},
  {id:"mlx",name:"MLX",category:"runtime",provider:"Apple machine learning research",source_url:"https://github.com/ml-explore/mlx",
   purpose:"Array and machine-learning framework for Apple silicon.",
   memory_note:"Verify supported device/runtime and available shared memory for the chosen checkpoint and other system workloads.",
   cost_note:"Use actual local equipment, electricity and workload metrics; no hardware purchase or model performance recommendation."},
];
export const AI_GPU_DIRECTORY=Object.freeze(entries.map(entry=>Object.freeze(entry)));
export const AI_GPU_DIRECTORY_NOTICE="Curated primary-source links, not a live catalog, price comparison, license grant, benchmark, eligibility or memory-fit verification. Verify exact model weights, format, context, hardware, runtime, terms and current rates independently. No provider calls or model downloads are performed.";

export function searchAiGpuDirectory(query="",category="all"){
  if(typeof query!=="string"||query.length>120||!["all","model","hosted","gpu","runtime"].includes(category)){
    throw new Error("Use a supported directory category and a search term of at most 120 characters.");
  }
  const term=query.trim().toLowerCase();
  return AI_GPU_DIRECTORY.filter(entry=>(category==="all"||entry.category===category)&&
    [entry.name,entry.provider,entry.purpose,entry.category].some(value=>value.toLowerCase().includes(term)));
}
