import { useEffect, useRef } from 'react'
import cytoscape from 'cytoscape'
import COSEBilkent from 'cytoscape-cose-bilkent'

// Register the layout
cytoscape.use(COSEBilkent)

/**
 * PPI Network Visualization Component
 * Shows drug targets (diamonds) and their neighborhood (circles)
 * before/after drug binding effects
 */
export default function NetworkVisualization({
  drugName,
  targets = [],
  genes = [],
  edges = [],
  diseaseLegend = [],
}) {
  const containerRef = useRef(null)
  const cyRef = useRef(null)

  useEffect(() => {
    if (!containerRef.current || !genes.length) return

    // Build node list
    const nodes = genes.map((gene) => ({
      data: {
        id: gene.id,
        label: gene.label || gene.id,
        isTarget: targets.includes(gene.id),
        diseases: gene.diseases || [],
        type: gene.type || 'gene',
      },
    }))

    // Build edge list
    const edgeElements = (edges || []).map((edge) => ({
      data: {
        id: `${edge.source}-${edge.target}`,
        source: edge.source,
        target: edge.target,
        weight: edge.weight || 1,
      },
    }))

    const elements = [...nodes, ...edgeElements]

    // Create Cytoscape instance
    const cy = cytoscape({
      container: containerRef.current,
      elements,
      style: [
        {
          selector: 'node',
          css: {
            'content': 'data(label)',
            'text-opacity': 0.7,
            'text-halign': 'center',
            'text-valign': 'center',
            'font-size': 10,
            'width': 20,
            'height': 20,
            'background-color': '#94a3b8',
            'shape': 'circle',
            'border-width': 1,
            'border-color': '#64748b',
          },
        },
        {
          selector: 'node:selected',
          css: {
            'border-width': 2,
            'border-color': '#06b6d4',
            'background-color': '#06b6d4',
          },
        },
        {
          selector: 'node[isTarget]',
          css: {
            'shape': 'diamond',
            'width': 24,
            'height': 24,
            'background-color': '#6366f1',
            'border-color': '#4f46e5',
          },
        },
        {
          selector: 'node[diseases]',
          css: {
            'background-color': '#f97316',
            'border-width': 2,
            'border-color': '#fde68a',
          },
        },
        {
          selector: 'edge',
          css: {
            'line-color': '#cbd5e1',
            'width': 1,
            'opacity': 0.6,
          },
        },
      ],
      layout: {
        name: 'cose-bilkent',
        directed: false,
        animate: true,
        animationDuration: 500,
        nodeDimensionsIncludeLabels: true,
        randomize: false,
      },
    })

    cyRef.current = cy

    // Fit to view
    cy.fit()

    return () => {
      cy.destroy()
      cyRef.current = null
    }
  }, [genes, edges, targets])

  return (
    <div
      ref={containerRef}
      style={{
        width: '100%',
        height: '500px',
        backgroundColor: '#f8fafc',
        border: '1px solid #e2e8f0',
        borderRadius: '0.5rem',
        position: 'relative',
      }}
    >
      <div
        style={{
          position: 'absolute',
          top: '1rem',
          left: '1rem',
          fontSize: '12px',
          color: '#64748b',
          zIndex: 10,
          backgroundColor: 'rgba(255, 255, 255, 0.9)',
          padding: '0.5rem',
          borderRadius: '0.25rem',
          pointerEvents: 'none',
        }}
      >
        <div>💎 Drug targets (diamonds in blue)</div>
        <div>○ Neighboring proteins (circles in gray)</div>
      </div>
    </div>
  )
}
