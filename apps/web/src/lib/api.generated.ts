// Generated from FastAPI OpenAPI. Run npm run api:types.
export interface paths {
    "/api/v1/health": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        /** Health */
        get: operations["health_api_v1_health_get"];
        put?: never;
        post?: never;
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/simulate": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Simulate */
        post: operations["simulate_api_v1_simulate_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
    "/api/v1/compare": {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        get?: never;
        put?: never;
        /** Compare */
        post: operations["compare_api_v1_compare_post"];
        delete?: never;
        options?: never;
        head?: never;
        patch?: never;
        trace?: never;
    };
}
export type webhooks = Record<string, never>;
export interface components {
    schemas: {
        /** AssumptionRange */
        AssumptionRange: {
            /** Lower */
            lower: number;
            /** Upper */
            upper: number;
        };
        /** ByteRange */
        ByteRange: {
            /** Lower */
            lower: number;
            /** Upper */
            upper: number;
        };
        /** CompareRequest */
        CompareRequest: {
            model: components["schemas"]["ModelArtifact"];
            workload: components["schemas"]["Workload"];
            /** Configurations */
            configurations: components["schemas"]["Configuration"][];
        };
        /** CompareResponse */
        CompareResponse: {
            /**
             * Comparison Id
             * Format: uuid
             */
            comparison_id: string;
            model: components["schemas"]["ModelArtifact"];
            workload: components["schemas"]["Workload"];
            /** Predictions */
            predictions: components["schemas"]["PredictionResponse"][];
        };
        /** Compatibility */
        Compatibility: {
            /**
             * Status
             * @enum {string}
             */
            status: "documented" | "unsupported" | "unknown";
            /** Reasons */
            reasons: string[];
            /** Sources */
            sources: string[];
        };
        /** Configuration */
        Configuration: {
            hardware: components["schemas"]["Hardware"];
            runtime: components["schemas"]["Runtime"];
            placement: components["schemas"]["Placement"];
            memory?: components["schemas"]["MemoryAssumptions"];
        };
        /** Estimate */
        Estimate: {
            /** Estimator Version */
            estimator_version: string;
            /**
             * Units
             * @default bytes
             * @constant
             */
            units: "bytes";
            inputs: components["schemas"]["SimulationRequest"];
            gpu: components["schemas"]["MemoryBudget"];
            ram: components["schemas"]["MemoryBudget"];
            /** Kv Cache Bytes */
            kv_cache_bytes: number | null;
            /** Kv Cache Baseline Bytes */
            kv_cache_baseline_bytes: number | null;
            kv_cache_allocation_bytes: components["schemas"]["ByteRange"] | null;
            /** Allocated Context Tokens Per Request */
            allocated_context_tokens_per_request: number | null;
            /** Kv Allocation Policy */
            kv_allocation_policy: string;
            /**
             * Theoretical Fit
             * @enum {string}
             */
            theoretical_fit: "fits" | "exceeds" | "borderline" | "unknown";
            /**
             * Fit State
             * @enum {string}
             */
            fit_state: "supported" | "supported_with_offload" | "unlikely" | "unknown_unsupported";
            compatibility: components["schemas"]["Compatibility"];
            evidence: components["schemas"]["Evidence"];
            /** Assumptions */
            assumptions: string[];
            /** Warnings */
            warnings: string[];
            /** Missing Fields */
            missing_fields: string[];
        };
        /** Evidence */
        Evidence: {
            /**
             * Level
             * @default experimental
             * @enum {string}
             */
            level: "measured" | "calibrated" | "experimental";
            /**
             * Description
             * @default Analytical estimate with unvalidated assumptions; no empirical validation.
             */
            description: string;
        };
        /** GPU */
        GPU: {
            /** Vendor */
            vendor?: string | null;
            /** Architecture */
            architecture?: string | null;
            /**
             * Memory Kind
             * @default unknown
             * @enum {string}
             */
            memory_kind: "dedicated" | "shared" | "unknown";
            /** Usable Vram Bytes */
            usable_vram_bytes?: number | null;
        };
        /** HTTPValidationError */
        HTTPValidationError: {
            /** Detail */
            detail?: components["schemas"]["ValidationError"][];
        };
        /** Hardware */
        Hardware: {
            /** Label */
            label: string;
            /** Os */
            os?: string | null;
            /** Cpu */
            cpu?: string | null;
            /** Cpu Architecture */
            cpu_architecture?: string | null;
            /** Ram Bytes */
            ram_bytes?: number | null;
            /** Power Limit Watts */
            power_limit_watts?: number | null;
            gpu?: components["schemas"]["GPU"] | null;
            provenance?: components["schemas"]["Provenance"];
        };
        /** HealthResponse */
        HealthResponse: {
            /** Status */
            status: string;
            /** Database */
            database: string;
            /** Estimator Version */
            estimator_version: string;
            /**
             * Telemetry Enabled
             * @default false
             */
            telemetry_enabled: boolean;
        };
        /** MemoryAssumptions */
        MemoryAssumptions: {
            gpu_compute?: components["schemas"]["AssumptionRange"] | null;
            gpu_runtime?: components["schemas"]["AssumptionRange"] | null;
            gpu_headroom?: components["schemas"]["AssumptionRange"] | null;
            ram_process?: components["schemas"]["AssumptionRange"] | null;
            ram_runtime?: components["schemas"]["AssumptionRange"] | null;
            ram_headroom?: components["schemas"]["AssumptionRange"] | null;
        };
        /** MemoryBudget */
        MemoryBudget: {
            /** Used */
            used: boolean;
            /** Capacity Bytes */
            capacity_bytes: number | null;
            /** Components */
            components: {
                [key: string]: components["schemas"]["ByteRange"] | null;
            };
            allocation_bytes: components["schemas"]["ByteRange"] | null;
            required_bytes: components["schemas"]["ByteRange"] | null;
            remaining_bytes: components["schemas"]["RemainingRange"] | null;
            /**
             * Fit
             * @enum {string}
             */
            fit: "fits" | "exceeds" | "borderline" | "unknown";
        };
        /** ModelArtifact */
        ModelArtifact: {
            /** Label */
            label: string;
            /** Revision */
            revision?: string | null;
            /** Architecture */
            architecture?: string | null;
            /** Format */
            format?: string | null;
            /** Quantization */
            quantization?: string | null;
            /** Artifact Bytes */
            artifact_bytes?: number | null;
            /** Layers */
            layers?: number | null;
            /** Attention Heads */
            attention_heads?: number | null;
            /** Kv Heads */
            kv_heads?: number | null;
            /** Head Dim */
            head_dim?: number | null;
            /** Attention Variant */
            attention_variant?: string | null;
            /** Kv Dtype */
            kv_dtype?: string | null;
            /** Parameter Count */
            parameter_count?: number | null;
            /** Active Parameters */
            active_parameters?: number | null;
            provenance?: components["schemas"]["Provenance"];
        };
        /** Placement */
        Placement: {
            /**
             * Weights
             * @enum {string}
             */
            weights: "cpu" | "gpu" | "split";
            /** Gpu Weight Bytes */
            gpu_weight_bytes?: number | null;
            /**
             * Kv Cache
             * @enum {string}
             */
            kv_cache: "cpu" | "gpu";
        };
        /** PredictionResponse */
        PredictionResponse: {
            /**
             * Prediction Id
             * Format: uuid
             */
            prediction_id: string;
            result: components["schemas"]["Estimate"];
        };
        /** Provenance */
        Provenance: {
            /**
             * Origin
             * @default user_supplied
             * @enum {string}
             */
            origin: "user_supplied" | "synthetic";
            /**
             * Description
             * @default User-declared metadata; not independently verified.
             */
            description: string;
        };
        /** RemainingRange */
        RemainingRange: {
            /** Lower */
            lower: number;
            /** Upper */
            upper: number;
        };
        /** Runtime */
        Runtime: {
            /** Backend */
            backend?: string | null;
            /** Version */
            version?: string | null;
            /**
             * Device
             * @enum {string}
             */
            device: "cpu" | "cuda";
            provenance?: components["schemas"]["Provenance"];
        };
        /** SimulationRequest */
        SimulationRequest: {
            configuration: components["schemas"]["Configuration"];
            model: components["schemas"]["ModelArtifact"];
            workload: components["schemas"]["Workload"];
        };
        /** ValidationError */
        ValidationError: {
            /** Location */
            loc: (string | number)[];
            /** Message */
            msg: string;
            /** Error Type */
            type: string;
            /** Input */
            input?: unknown;
            /** Context */
            ctx?: Record<string, never>;
        };
        /** Workload */
        Workload: {
            /** Context Tokens */
            context_tokens: number;
            /** Batch Tokens */
            batch_tokens: number;
            /** Microbatch Tokens */
            microbatch_tokens: number;
            /** Input Tokens */
            input_tokens: number;
            /** Output Tokens */
            output_tokens: number;
            /** Concurrent Requests */
            concurrent_requests: number;
        };
    };
    responses: never;
    parameters: never;
    requestBodies: never;
    headers: never;
    pathItems: never;
}
export type $defs = Record<string, never>;
export interface operations {
    health_api_v1_health_get: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody?: never;
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HealthResponse"];
                };
            };
        };
    };
    simulate_api_v1_simulate_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["SimulationRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["PredictionResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
    compare_api_v1_compare_post: {
        parameters: {
            query?: never;
            header?: never;
            path?: never;
            cookie?: never;
        };
        requestBody: {
            content: {
                "application/json": components["schemas"]["CompareRequest"];
            };
        };
        responses: {
            /** @description Successful Response */
            200: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["CompareResponse"];
                };
            };
            /** @description Validation Error */
            422: {
                headers: {
                    [name: string]: unknown;
                };
                content: {
                    "application/json": components["schemas"]["HTTPValidationError"];
                };
            };
        };
    };
}
