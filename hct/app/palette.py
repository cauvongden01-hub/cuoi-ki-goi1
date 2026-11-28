"""Shared UI-only colors and typography; no model parameters."""
FONT = 'Merriweather, Georgia, Times New Roman, serif'
COLORS = {'CEIL':'#7352A3','FLOOR':'#BE7C47','alert':'#BC5264',
          'low':'#F8EBD6','middle':'#EEE7F5','high':'#DDEFE7',
          'ink':'#293247','muted':'#757888','grid':'#E8E6EC'}


def chart_theme(fig, *, height=360):
    fig.update_layout(font={'family':FONT,'size':12,'color':COLORS['ink']},height=height,
        paper_bgcolor='rgba(0,0,0,0)',plot_bgcolor='rgba(0,0,0,0)',
        margin={'l':48,'r':24,'t':64,'b':42},
        legend={'orientation':'h','x':1,'xanchor':'right','y':1.14,'yanchor':'bottom'},
        hoverlabel={'font_family':FONT,'bgcolor':'#FFFDFA'},hovermode='x unified')
    fig.update_xaxes(gridcolor=COLORS['grid'],zeroline=False,automargin=True)
    fig.update_yaxes(gridcolor=COLORS['grid'],zeroline=False,automargin=True)
    return fig
