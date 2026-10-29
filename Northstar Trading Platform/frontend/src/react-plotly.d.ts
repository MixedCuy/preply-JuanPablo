declare module 'react-plotly.js' {
  import type { Component } from 'react'
  import type { Config, Data, Layout } from 'plotly.js'

  export type PlotParams = {
    data: Data[]
    layout?: Partial<Layout>
    config?: Partial<Config>
    useResizeHandler?: boolean
    style?: React.CSSProperties
    className?: string
  }

  export default class Plot extends Component<PlotParams> {}
}

declare module 'react-plotly.js/factory' {
  import type { ComponentType } from 'react'
  import type { PlotParams } from 'react-plotly.js'
  export default function createPlotlyComponent(plotly: unknown): ComponentType<PlotParams>
}

declare module 'plotly.js/lib/core' {
  const Plotly: { register: (traces: unknown[]) => void }
  export default Plotly
}

declare module 'plotly.js/lib/candlestick' { const trace: unknown; export default trace }
declare module 'plotly.js/lib/scatter' { const trace: unknown; export default trace }
declare module 'plotly.js/lib/bar' { const trace: unknown; export default trace }
