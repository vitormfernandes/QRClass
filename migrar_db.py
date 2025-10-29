"""
Script para migrar o banco de dados adicionando o campo dia_semana
"""
import sqlite3

def migrar_banco():
    try:
        conn = sqlite3.connect('instance/presencas.db')
        cursor = conn.cursor()
        
        # Verificar se a coluna já existe
        cursor.execute("PRAGMA table_info(aulas)")
        colunas = [col[1] for col in cursor.fetchall()]
        
        if 'dia_semana' not in colunas:
            print("Adicionando coluna 'dia_semana' na tabela 'aulas'...")
            cursor.execute("ALTER TABLE aulas ADD COLUMN dia_semana VARCHAR(20)")
            conn.commit()
            print("✅ Coluna adicionada com sucesso!")
        else:
            print("ℹ️  Coluna 'dia_semana' já existe no banco de dados.")
        
        conn.close()
        print("\n✅ Migração concluída!")
        
    except Exception as e:
        print(f"❌ Erro na migração: {e}")

if __name__ == '__main__':
    migrar_banco()
