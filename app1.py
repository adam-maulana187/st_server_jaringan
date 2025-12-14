import streamlit as st
import random
import math
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import numpy as np

# Set page configuration
st.set_page_config(
    page_title="Simulasi Jaringan Komputer - 3 Server",
    page_icon="🖥️",
    layout="wide"
)

class NetworkSimulation:
    def __init__(self, num_servers=3, service_mean=3, arrival_interval=0.5, 
                 queue_capacity=10, simulation_time=300, seed=None):
        self.num_servers = num_servers
        self.service_mean = service_mean
        self.arrival_interval = arrival_interval
        self.queue_capacity = queue_capacity
        self.simulation_time = simulation_time
        
        # Inisialisasi sistem
        self.time = 0.0
        self.queue = []
        self.servers = [None] * num_servers
        self.next_arrival_time = 0.0
        self.next_departure_times = [float('inf')] * num_servers
        
        # Statistik
        self.events = []
        self.event_log = []
        self.rejected_count = 0
        self.served_count = 0
        self.total_queue_length = 0.0
        self.queue_length_samples = 0.0
        self.busy_time = [0.0] * num_servers
        
        # Set seed jika ada
        if seed is not None:
            random.seed(seed)
    
    def exponential(self, mean):
        """Generate random variate dari distribusi eksponensial"""
        return -mean * math.log(1.0 - random.random())
    
    def run(self):
        """Menjalankan simulasi"""
        # Jadwalkan kedatangan pertama
        self.next_arrival_time = self.arrival_interval
        
        # Loop simulasi
        while self.time < self.simulation_time:
            # Cari event terdekat
            next_event_time = min(self.next_arrival_time, *self.next_departure_times)
            if next_event_time > self.simulation_time:
                break
            
            # Update statistik antrian
            time_elapsed = next_event_time - self.time
            self.total_queue_length += len(self.queue) * time_elapsed
            self.queue_length_samples += time_elapsed
            
            # Update waktu sibuk server
            for i in range(self.num_servers):
                if self.servers[i] is not None:
                    self.busy_time[i] += time_elapsed
            
            # Update waktu simulasi
            self.time = next_event_time
            
            # Proses event
            if next_event_time == self.next_arrival_time:
                self.process_arrival()
            else:
                # Proses keberangkatan
                server_index = self.next_departure_times.index(next_event_time)
                self.process_departure(server_index)
        
        # Hitung statistik akhir
        self.calculate_statistics()
    
    def process_arrival(self):
        """Memproses kedatangan entitas"""
        entity_id = len(self.events) + 1
        
        # Cek apakah antrian penuh
        if len(self.queue) >= self.queue_capacity:
            # Antrian penuh, tolak entitas (subkontrak)
            self.rejected_count += 1
            self.log_event(f"Entitas {entity_id} ditolak (antrian penuh) pada waktu {self.time:.2f}")
            self.events.append({
                'time': self.time,
                'event': 'Rejected',
                'entity': entity_id,
                'server': None,
                'queue_length': len(self.queue),
                'rejected': 1
            })
        else:
            # Masuk antrian
            self.queue.append(entity_id)
            self.log_event(f"Entitas {entity_id} tiba dan masuk antrian pada waktu {self.time:.2f}. Panjang antrian: {len(self.queue)}")
            self.events.append({
                'time': self.time,
                'event': 'Arrival',
                'entity': entity_id,
                'server': None,
                'queue_length': len(self.queue),
                'rejected': 0
            })
        
        # Jadwalkan kedatangan berikutnya
        self.next_arrival_time = self.time + self.arrival_interval
        
        # Coba mulai layani di server yang idle
        self.assign_queue_to_servers()
    
    def process_departure(self, server_index):
        """Memproses keberangkatan entitas dari server"""
        entity_id = self.servers[server_index]
        self.log_event(f"Entitas {entity_id} selesai dilayani oleh Server {server_index+1} pada waktu {self.time:.2f}")
        self.events.append({
            'time': self.time,
            'event': 'Departure',
            'entity': entity_id,
            'server': server_index + 1,
            'queue_length': len(self.queue),
            'rejected': 0
        })
        self.served_count += 1
        
        # Kosongkan server
        self.servers[server_index] = None
        self.next_departure_times[server_index] = float('inf')
        
        # Coba layani antrian berikutnya
        self.assign_queue_to_servers()
    
    def assign_queue_to_servers(self):
        """Menugaskan entitas dari antrian ke server yang idle"""
        for i in range(self.num_servers):
            if self.servers[i] is None and self.queue:
                # Ambil entitas dari depan antrian
                entity_id = self.queue.pop(0)
                self.servers[i] = entity_id
                
                # Generate waktu pelayanan eksponensial
                service_time = self.exponential(self.service_mean)
                self.next_departure_times[i] = self.time + service_time
                self.log_event(f"Entitas {entity_id} mulai dilayani oleh Server {i+1} pada waktu {self.time:.2f}. Estimasi selesai: {self.next_departure_times[i]:.2f}")
    
    def log_event(self, message):
        """Mencatat log event"""
        self.event_log.append(message)
    
    def calculate_statistics(self):
        """Menghitung statistik akhir simulasi"""
        # Rata-rata panjang antrian
        if self.time > 0:
            self.avg_queue_length = self.total_queue_length / self.time
        else:
            self.avg_queue_length = 0
        
        # Utilisasi setiap server
        self.server_utilization = []
        for i in range(self.num_servers):
            if self.time > 0:
                self.server_utilization.append(self.busy_time[i] / self.time)
            else:
                self.server_utilization.append(0)
        
        # Total entitas yang datang
        self.total_arrivals = len([e for e in self.events if e['event'] in ['Arrival', 'Rejected']])
        
        # Proporsi entitas yang ditolak
        if self.total_arrivals > 0:
            self.rejection_proportion = self.rejected_count / self.total_arrivals
        else:
            self.rejection_proportion = 0

def create_queue_visualization(sim):
    """Membuat visualisasi antrian dan server"""
    fig = go.Figure()
    
    # Data untuk server
    server_status = []
    for i, server in enumerate(sim.servers):
        if server is None:
            server_status.append('Idle')
        else:
            server_status.append(f'Serving Entity {server}')
    
    # Tambahkan bar untuk server utilization
    fig.add_trace(go.Bar(
        x=[f'Server {i+1}' for i in range(sim.num_servers)],
        y=sim.server_utilization,
        name='Utilization',
        marker_color=['#FF6B6B', '#4ECDC4', '#45B7D1'][:sim.num_servers],
        text=[f'{util:.1%}' for util in sim.server_utilization],
        textposition='auto',
    ))
    
    fig.update_layout(
        title='Server Utilization',
        yaxis_title='Utilization (%)',
        yaxis=dict(tickformat='.0%'),
        height=400
    )
    
    return fig

def create_queue_history_chart(sim):
    """Membuat chart riwayat panjang antrian"""
    if not sim.events:
        return None
    
    # Ekstrak data antrian dari events
    queue_history = []
    current_time = 0
    current_queue = 0
    
    for event in sim.events:
        queue_history.append({
            'time': event['time'],
            'queue_length': event['queue_length'],
            'event_type': event['event']
        })
    
    df = pd.DataFrame(queue_history)
    
    fig = px.line(df, x='time', y='queue_length', 
                  title='Queue Length Over Time',
                  labels={'time': 'Time (minutes)', 'queue_length': 'Queue Length'},
                  color_discrete_sequence=['#FF6B6B'])
    
    # Tambahkan titik untuk event
    fig.add_trace(go.Scatter(
        x=df['time'],
        y=df['queue_length'],
        mode='markers',
        marker=dict(
            size=8,
            color=df['event_type'].map({'Arrival': '#4ECDC4', 'Departure': '#45B7D1', 'Rejected': '#FFA726'}),
            symbol=df['event_type'].map({'Arrival': 'circle', 'Departure': 'square', 'Rejected': 'x'})
        ),
        name='Events',
        hovertemplate='Time: %{x:.2f}<br>Queue: %{y}<br>Event: %{text}',
        text=df['event_type']
    ))
    
    fig.update_layout(
        height=400,
        hovermode='x unified'
    )
    
    return fig

def create_event_timeline(sim):
    """Membuat timeline event"""
    if not sim.events:
        return None
    
    # Ambil 20 event terakhir untuk timeline
    recent_events = sim.events[-20:] if len(sim.events) > 20 else sim.events
    
    # Buat data untuk timeline
    timeline_data = []
    for event in recent_events:
        color = {
            'Arrival': '#4ECDC4',
            'Departure': '#45B7D1',
            'Rejected': '#FFA726'
        }.get(event['event'], '#999999')
        
        timeline_data.append({
            'Entity': f"Entity {event['entity']}",
            'Time': event['time'],
            'Event': event['event'],
            'Server': event['server'] if event['server'] else 'Queue',
            'Queue Length': event['queue_length'],
            'Color': color
        })
    
    df = pd.DataFrame(timeline_data)
    
    fig = px.scatter(df, x='Time', y='Event',
                     color='Event',
                     size='Queue Length',
                     hover_data=['Entity', 'Server', 'Queue Length'],
                     title='Event Timeline (Last 20 Events)',
                     color_discrete_map={
                         'Arrival': '#4ECDC4',
                         'Departure': '#45B7D1',
                         'Rejected': '#FFA726'
                     })
    
    fig.update_layout(
        height=400,
        showlegend=True
    )
    
    return fig

def main():
    # Header aplikasi
    st.title("🖥️ Simulasi Jaringan Komputer dengan 3 Server")
    st.markdown("---")
    
    # Sidebar untuk parameter input
    with st.sidebar:
        st.header("⚙️ Parameter Simulasi")
        
        # Mode simulasi
        simulation_mode = st.radio(
            "Pilih Mode Simulasi:",
            ["Default", "Custom"]
        )
        
        if simulation_mode == "Default":
            num_servers = 3
            service_mean = 3.0
            arrival_interval = 0.5
            queue_capacity = 10
            simulation_time = 300.0
            seed = 42
            
            st.success("Parameter Default Aktif")
            st.caption("Nilai sesuai soal tugas metlit")
            
        else:
            st.subheader("Parameter Custom")
            
            num_servers = st.number_input(
                "Jumlah Server:",
                min_value=1,
                max_value=10,
                value=3,
                step=1
            )
            
            col1, col2 = st.columns(2)
            with col1:
                service_mean = st.number_input(
                    "Rata-rata Waktu Pelayanan (menit):",
                    min_value=0.1,
                    max_value=30.0,
                    value=3.0,
                    step=0.5
                )
                
                queue_capacity = st.number_input(
                    "Kapasitas Antrian:",
                    min_value=1,
                    max_value=100,
                    value=10,
                    step=1
                )
            
            with col2:
                arrival_interval = st.number_input(
                    "Interval Kedatangan (menit):",
                    min_value=0.1,
                    max_value=10.0,
                    value=0.5,
                    step=0.1
                )
                
                simulation_time = st.number_input(
                    "Waktu Simulasi (menit):",
                    min_value=1.0,
                    max_value=1000.0,
                    value=300.0,
                    step=10.0
                )
            
            seed = st.number_input(
                "Random Seed (untuk reproducibility):",
                value=42,
                step=1
            )
        
        # Tombol jalankan simulasi
        run_simulation = st.button("🚀 Jalankan Simulasi", type="primary", use_container_width=True)
    
    # Main content area
    if run_simulation:
        # Inisialisasi progress bar
        progress_bar = st.progress(0)
        status_text = st.empty()
        
        # Jalankan simulasi
        status_text.text("Memulai simulasi...")
        
        sim = NetworkSimulation(
            num_servers=num_servers,
            service_mean=service_mean,
            arrival_interval=arrival_interval,
            queue_capacity=queue_capacity,
            simulation_time=simulation_time,
            seed=seed
        )
        
        # Simulasi dijalankan (ini masih blocking, tapi untuk demo cukup)
        status_text.text("Menjalankan simulasi...")
        sim.run()
        
        progress_bar.progress(100)
        status_text.text("Simulasi selesai!")
        
        # Tampilkan hasil
        st.header("📊 Hasil Simulasi")
        
        # Bagian 1: Parameter Simulasi
        with st.expander("📋 Parameter Simulasi", expanded=True):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.metric("Jumlah Server", num_servers)
                st.metric("Rata-rata Waktu Pelayanan", f"{service_mean} menit")
            
            with col2:
                st.metric("Interval Kedatangan", f"{arrival_interval} menit")
                st.metric("Kapasitas Antrian", queue_capacity)
            
            with col3:
                st.metric("Waktu Simulasi", f"{simulation_time} menit")
                st.metric("Random Seed", seed)
        
        # Bagian 2: Statistik Utama
        st.subheader("📈 Statistik Sistem")
        
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric(
                "Total Entitas yang Datang", 
                sim.total_arrivals,
                help="Jumlah total entitas yang datang selama simulasi"
            )
        
        with col2:
            st.metric(
                "Entitas yang Dilayani", 
                sim.served_count,
                f"{sim.served_count/sim.total_arrivals*100:.1f}%" if sim.total_arrivals > 0 else "0%",
                help="Jumlah entitas yang berhasil dilayani"
            )
        
        with col3:
            st.metric(
                "Entitas yang Ditolak", 
                sim.rejected_count,
                f"{sim.rejection_proportion*100:.1f}%",
                delta_color="inverse",
                help="Jumlah entitas yang ditolak karena antrian penuh"
            )
        
        with col4:
            st.metric(
                "Rata-rata Panjang Antrian", 
                f"{sim.avg_queue_length:.2f}",
                help="Panjang antrian rata-rata selama simulasi"
            )
        
        # Bagian 3: Visualisasi
        st.subheader("📊 Visualisasi Hasil")
        
        # Visualisasi server utilization
        fig1 = create_queue_visualization(sim)
        st.plotly_chart(fig1, use_container_width=True)
        
        # Visualisasi riwayat antrian
        fig2 = create_queue_history_chart(sim)
        if fig2:
            st.plotly_chart(fig2, use_container_width=True)
        
        # Timeline event
        fig3 = create_event_timeline(sim)
        if fig3:
            st.plotly_chart(fig3, use_container_width=True)
        
        # Bagian 4: Data Detail
        st.subheader("📋 Detail Event")
        
        # Tampilkan tabel event
        if sim.events:
            # Konversi events ke DataFrame
            events_df = pd.DataFrame(sim.events)
            
            # Format kolom
            events_df['time'] = events_df['time'].round(2)
            events_df['server'] = events_df['server'].apply(lambda x: f"Server {x}" if pd.notnull(x) else "-")
            
            # Tampilkan dengan tabs
            tab1, tab2 = st.tabs(["📄 Tabel Event", "📈 Ringkasan"])
            
            with tab1:
                # Filter untuk jumlah baris
                show_all = st.checkbox("Tampilkan semua event", value=False)
                
                if show_all:
                    st.dataframe(events_df, use_container_width=True)
                else:
                    # Tampilkan 20 event terakhir
                    st.dataframe(events_df.tail(20), use_container_width=True)
                    st.caption(f"Menampilkan 20 event terakhir dari total {len(events_df)} event")
            
            with tab2:
                # Ringkasan statistik
                col1, col2 = st.columns(2)
                
                with col1:
                    st.markdown("**Statistik Event per Jenis:**")
                    event_counts = events_df['event'].value_counts()
                    
                    for event_type, count in event_counts.items():
                        percentage = count / len(events_df) * 100
                        st.progress(
                            percentage/100, 
                            text=f"{event_type}: {count} ({percentage:.1f}%)"
                        )
                
                with col2:
                    st.markdown("**Statistik Server:**")
                    
                    # Server utilization
                    for i, util in enumerate(sim.server_utilization):
                        st.metric(
                            f"Server {i+1} Utilization",
                            f"{util:.1%}",
                            help=f"Waktu sibuk: {sim.busy_time[i]:.1f} menit"
                        )
        
        # Bagian 5: Log Event
        with st.expander("📝 Log Event (10 terakhir)"):
            if sim.event_log:
                last_logs = sim.event_log[-10:] if len(sim.event_log) > 10 else sim.event_log
                
                for i, log in enumerate(last_logs, 1):
                    st.text(f"{i}. {log}")
            else:
                st.info("Tidak ada log event")
        
        # Bagian 6: Download hasil
        st.subheader("💾 Export Hasil")
        
        col1, col2 = st.columns(2)
        
        with col1:
            # Download sebagai CSV
            if sim.events:
                events_csv = pd.DataFrame(sim.events).to_csv(index=False)
                st.download_button(
                    label="📥 Download Data Event (CSV)",
                    data=events_csv,
                    file_name=f"events_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
        
        with col2:
            # Download laporan lengkap
            report_text = f"""LAPORAN SIMULASI JARINGAN KOMPUTER
{'='*50}

PARAMETER SIMULASI:
• Jumlah Server: {num_servers}
• Rata-rata Waktu Pelayanan: {service_mean} menit
• Interval Kedatangan: {arrival_interval} menit
• Kapasitas Antrian: {queue_capacity}
• Waktu Simulasi: {simulation_time} menit
• Random Seed: {seed}

STATISTIK SISTEM:
• Total Entitas yang Datang: {sim.total_arrivals}
• Total Entitas yang Dilayani: {sim.served_count}
• Total Entitas yang Ditolak: {sim.rejected_count}
• Persentase Ditolak: {sim.rejection_proportion:.2%}
• Rata-rata Panjang Antrian: {sim.avg_queue_length:.2f}

UTILISASI SERVER:
"""
            
            for i, util in enumerate(sim.server_utilization):
                report_text += f"• Server {i+1}: {util:.2%}\n"
            
            report_text += f"\nDibuat pada: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            
            st.download_button(
                label="📥 Download Laporan Lengkap (TXT)",
                data=report_text,
                file_name=f"simulation_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                mime="text/plain"
            )
        
        # Bagian 7: Analisis dan Rekomendasi
        with st.expander("🤔 Analisis dan Rekomendasi"):
            st.subheader("Analisis Sistem")
            
            # Analisis berdasarkan rejection rate
            if sim.rejection_proportion > 0.1:
                st.error("⚠️ **Tingkat penolakan tinggi (>10%)**")
                st.write("Sistem mengalami overload. Pertimbangkan untuk:")
                st.write("1. Menambah jumlah server")
                st.write("2. Meningkatkan kapasitas antrian")
                st.write("3. Mengurangi interval kedatangan")
            elif sim.rejection_proportion > 0.05:
                st.warning("⚠️ **Tingkat penolakan sedang (5-10%)**")
                st.write("Sistem mulai padat. Pantau secara berkala.")
            else:
                st.success("✅ **Tingkat penolakan rendah (<5%)**")
                st.write("Sistem berjalan dengan baik.")
            
            # Analisis berdasarkan server utilization
            avg_utilization = np.mean(sim.server_utilization)
            if avg_utilization > 0.9:
                st.warning("**Utilization server sangat tinggi (>90%)**")
                st.write("Server bekerja mendekati kapasitas maksimum.")
            elif avg_utilization > 0.7:
                st.info("**Utilization server optimal (70-90%)**")
                st.write("Server bekerja pada kapasitas yang baik.")
            else:
                st.info("**Utilization server rendah (<70%)**")
                st.write("Server memiliki kapasitas cadangan.")
            
            # Rekomendasi
            st.subheader("Rekomendasi")
            
            if sim.rejection_proportion > 0.1 or avg_utilization > 0.9:
                st.write("**Rekomendasi Utama:** Perlu ekspansi sistem")
                st.write("- Tambah 1-2 server tambahan")
                st.write("- Tingkatkan kapasitas antrian 50%")
            else:
                st.write("**Rekomendasi Utama:** Pertahankan konfigurasi saat ini")
                st.write("- Monitor kinerja secara berkala")
                st.write("- Siapkan rencana skala jika traffic meningkat")
    
    else:
        # Tampilan awal
        st.markdown("""
        ## Selamat datang di Simulasi Jaringan Komputer! 🌐
        
        Aplikasi ini mensimulasikan sistem antrian dengan **3 server** untuk jaringan komputer.
        
        ### 📋 **Deskripsi Sistem:**
        Sistem ini mensimulasikan:
        - **Kedatangan entitas** dengan interval konstan
        - **Waktu pelayanan** berdistribusi eksponensial
        - **Antrian terbatas** dengan kapasitas tertentu
        - **3 server** yang bekerja paralel
        - **Penolakan entitas** saat antrian penuh (subkontrak)
        
        ### 🎯 **Fitur Simulasi:**
        1. **Parameter yang dapat dikustomisasi**
        2. **Visualisasi real-time** hasil simulasi
        3. **Analisis statistik** lengkap
        4. **Download hasil** dalam berbagai format
        5. **Rekomendasi sistem** berdasarkan hasil
        
        ### ⚙️ **Parameter Default (sesuai soal):**
        - **Jumlah Server:** 3
        - **Rata-rata Waktu Pelayanan:** 3 menit
        - **Interval Kedatangan:** 0.5 menit
        - **Kapasitas Antrian:** 10 entitas
        - **Waktu Simulasi:** 300 menit
        
        ### 🚀 **Cara Menggunakan:**
        1. Atur parameter di **sidebar** ←
        2. Klik tombol **"Jalankan Simulasi"**
        3. Lihat hasil di panel utama
        4. Download hasil jika diperlukan
        
        ---
        
        ### 📊 **Metrik yang Dihasilkan:**
        - Utilisasi setiap server
        - Panjang antrian rata-rata
        - Jumlah entitas yang dilayani
        - Jumlah entitas yang ditolak
        - Timeline event simulasi
        """)
        
        # Tampilkan diagram sistem
        st.info("💡 **Tips:** Gunakan mode **Custom** di sidebar untuk mengeksplorasi berbagai skenario sistem!")

if __name__ == "__main__":
    main()