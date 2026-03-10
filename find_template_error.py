# find_template_error.py
import os

templates_dir = 'app/templates'

for filename in os.listdir(templates_dir):
    if filename.endswith('.html'):
        filepath = os.path.join(templates_dir, filename)
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            
        # Count tags
        if_count = content.count('{% if ')
        endif_count = content.count('{% endif %}')
        for_count = content.count('{% for ')
        endfor_count = content.count('{% endfor %}')
        block_count = content.count('{% block ')
        endblock_count = content.count('{% endblock %}')
        
        print(f"\n{filename}:")
        if_status = 'OK' if if_count == endif_count else 'ERROR'
        for_status = 'OK' if for_count == endfor_count else 'ERROR'
        block_status = 'OK' if block_count == endblock_count else 'ERROR'
        
        print(f"  if tags: {if_count}, endif tags: {endif_count} - {if_status}")
        print(f"  for tags: {for_count}, endfor tags: {endfor_count} - {for_status}")
        print(f"  block tags: {block_count}, endblock tags: {endblock_count} - {block_status}")