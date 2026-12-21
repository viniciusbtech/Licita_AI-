# Licita_AI — Front-end

Execute na pasta frontend com npm install e npm run dev. Acesse http://localhost:3000.

Por padrão o front usa a API real. A demonstração local, sem back-end, só existe em desenvolvimento e com `NEXT_PUBLIC_DEMO_MODE=true`. Em /admin/login, use admin@demo.local e LicitaDemo123. A sessão dura uma hora. O modo demonstrativo é desabilitado no build de produção.

Para testar a API, copie .env.example para .env.local e ajuste NEXT_PUBLIC_API_URL. O contrato provisório usa POST /auth/login com JSON {email, password}, resposta {access_token, expires_in} em segundos, e GET /auth/me com Bearer, resposta {email, role: "ADMIN"}. A sessão utiliza sessionStorage e valida o usuário ao restaurar. O contrato definitivo será alinhado com o backend, que deverá validar tokens e permissões em todas as operações administrativas.

Verifique com npm run typecheck e npm run build.

A página inicial reúne indicadores, filtros, gráficos, tabela de processos e um assistente lateral recolhível. As rotas /processos e /assistente oferecem as visualizações dedicadas. No modo demonstrativo, os 300 registros são lidos de ../data/mock e os indicadores usam a data-base 01/12/2026. As consultas rápidas do assistente aplicam filtros localmente. As consultas livres com IA, a API de processos e as operações administrativas dependem da integração prevista nas tasks específicas.

## Idiomas

O portal detecta automaticamente o idioma preferencial do navegador pelo cabeçalho Accept-Language. Português usa pt-BR e os demais idiomas usam inglês. A escolha manual no seletor PT-BR / EN é salva por um ano no navegador. As novas telas devem usar as chaves em src/lib/translations.ts e o hook useLanguage, incluindo mensagens de erro e acessibilidade.
