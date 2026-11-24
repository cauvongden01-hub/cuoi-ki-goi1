"""Shared UI-only colors and typography; no model parameters."""
FONT = 'Be Vietnam Pro, Inter, Segoe UI, Arial, sans-serif'
COLORS = {'CEIL':'#8454CD','FLOOR':'#E19A52','alert':'#C35465',
          'low':'#FFF0D6','middle':'#EEE5FA','high':'#DDEFE7',
          'ink':'#39284F','muted':'#8A7D95','grid':'#E9DFF0'}


def chart_theme(fig, *, height=360):
    fig.update_layout(font={'family':FONT,'size':12,'color':COLORS['ink']},height=height,
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        margin={'l':48,'r':24,'t':64,'b':42},
        legend={'orientation':'h','x':1,'xanchor':'right','y':1.14,'yanchor':'bottom'},
        hoverlabel={'font_family':FONT,'bgcolor':'#FFFDFA'},hovermode='x unified')
    fig.update_xaxes(gridcolor=COLORS['grid'],zeroline=False,automargin=True)
    fig.update_yaxes(gridcolor=COLORS['grid'],zeroline=False,automargin=True)
    return fig
